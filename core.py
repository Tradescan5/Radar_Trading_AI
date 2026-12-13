
Core
 · PY
"""Motore del desk: dati, indicatori, agenti IA, piano di trade e journal."""
import json
import re
import sqlite3
import time
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
 
import numpy as np
import pandas as pd
import yfinance as yf
 
DB_PATH = "journal.db"
 
PERIOD_BY_INTERVAL = {"5m": "5d", "15m": "30d", "30m": "30d", "1h": "90d", "1d": "1y", "1wk": "5y"}
HTF = {"5m": "1h", "15m": "1h", "30m": "1d", "1h": "1d", "1d": "1wk"}
 
 
# ----------------------------------------------------------------- DATI
def _flatten(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df
 
 
def get_data(ticker: str, interval: str) -> pd.DataFrame:
    df = yf.download(ticker, period=PERIOD_BY_INTERVAL[interval], interval=interval,
                     auto_adjust=True, progress=False)
    if df is None or df.empty:
        raise ValueError(f"Nessun dato per {ticker} ({interval}). Controlla il simbolo (es. BTC-USD, EURUSD=X, AAPL).")
    df = _flatten(df)[["Open", "High", "Low", "Close", "Volume"]].dropna()
    return df
 
 
def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    c = d["Close"]
    for n in (20, 50, 200):
        d[f"EMA{n}"] = c.ewm(span=n, adjust=False).mean()
    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    d["RSI"] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    d["MACD"] = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    d["MACD_SIG"] = d["MACD"].ewm(span=9, adjust=False).mean()
    d["MACD_HIST"] = d["MACD"] - d["MACD_SIG"]
    prev = c.shift(1)
    tr = pd.concat([d["High"] - d["Low"], (d["High"] - prev).abs(), (d["Low"] - prev).abs()], axis=1).max(axis=1)
    d["ATR"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    sma, sd = c.rolling(20).mean(), c.rolling(20).std()
    d["BB_UP"], d["BB_LOW"] = sma + 2 * sd, sma - 2 * sd
    d["VOL_AVG"] = d["Volume"].rolling(20).mean()
    return d
 
 
def snapshot(df: pd.DataFrame, n: int = 10) -> dict:
    d = add_indicators(df)
    last = d.iloc[-1]
    rd = lambda x: None if pd.isna(x) else round(float(x), 5)
    look = d.tail(50)
    vol_ratio = rd(last["Volume"] / last["VOL_AVG"]) if last["VOL_AVG"] and last["VOL_AVG"] > 0 else None
    return {
        "last_close": rd(last["Close"]),
        "ema20": rd(last["EMA20"]), "ema50": rd(last["EMA50"]), "ema200": rd(last["EMA200"]),
        "rsi14": rd(last["RSI"]),
        "macd": rd(last["MACD"]), "macd_signal": rd(last["MACD_SIG"]), "macd_hist": rd(last["MACD_HIST"]),
        "atr14": rd(last["ATR"]),
        "bollinger_upper": rd(last["BB_UP"]), "bollinger_lower": rd(last["BB_LOW"]),
        "volume_vs_avg20": vol_ratio,
        "range_50_high": rd(look["High"].max()), "range_50_low": rd(look["Low"].min()),
        "change_pct_20_candles": rd((last["Close"] / d["Close"].iloc[-21] - 1) * 100) if len(d) > 21 else None,
        "last_candles": [
            {"t": str(i), "o": rd(r["Open"]), "h": rd(r["High"]), "l": rd(r["Low"]), "c": rd(r["Close"])}
            for i, r in d.tail(n).iterrows()
        ],
    }
 
 
def get_news(ticker: str, limit: int = 8) -> list:
    try:
        items = yf.Ticker(ticker).news or []
    except Exception:
        return []
    out = []
    for it in items[:limit]:
        c = it.get("content", it)
        title = c.get("title") or it.get("title")
        if title:
            out.append({"title": title, "summary": (c.get("summary") or "")[:300],
                        "published": str(c.get("pubDate") or it.get("providerPublishTime") or "")})
    return out
 
 
# ----------------------------------------------------------------- AGENTI
COMMON = (
    "Fai parte di un desk di trading composto da più agenti. Rispondi SOLO con un oggetto JSON valido, "
    "senza testo extra. Basati esclusivamente sui dati forniti: non inventare numeri, notizie o livelli. "
    "Se il segnale è debole o contraddittorio scegli 'neutral' e una confidenza bassa. "
    "Scrivi in italiano, in modo sintetico."
)
 
AGENTS = {
    "technical": {
        "name": "Analista Tecnico", "icon": "📊",
        "system": COMMON + " Ruolo: analista tecnico sul timeframe operativo (trend, momentum, volatilità, "
                  "livelli, price action sulle ultime candele). Schema: "
                  '{"bias":"long|short|neutral","confidence":0-100,"setup":"descrizione breve",'
                  '"key_levels":{"support":[numeri],"resistance":[numeri]},"reasoning":"..."}',
    },
    "higher_tf": {
        "name": "Stratega Multi-Timeframe", "icon": "🧭",
        "system": COMMON + " Ruolo: valuti il trend del timeframe superiore e dici se il timeframe operativo "
                  "è allineato o in controtendenza. Regola: operare contro il trend superiore richiede prove forti. "
                  'Schema: {"bias":"long|short|neutral","confidence":0-100,"htf_trend":"up|down|range",'
                  '"alignment":"aligned|counter|unclear","reasoning":"..."}',
    },
    "sentiment": {
        "name": "Analista Sentiment & News", "icon": "📰",
        "system": COMMON + " Ruolo: leggi le notizie recenti e valuti catalizzatori e rischi evento. "
                  "Se non ci sono notizie utili, bias 'neutral' e confidenza bassa. "
                  'Schema: {"bias":"long|short|neutral","confidence":0-100,"catalysts":["..."],'
                  '"event_risks":["..."],"reasoning":"..."}',
    },
    "devil": {
        "name": "Avvocato del Diavolo", "icon": "😈",
        "system": COMMON + " Ruolo: contesti il consenso degli analisti. Cerca bias di conferma, segnali ignorati, "
                  "scenari in cui il trade fallisce. Sii critico ma concreto. "
                  'Schema: {"strongest_counter_argument":"...","hidden_risks":["..."],'
                  '"consensus_quality":"solid|fragile","confidence_adjustment":-30..0}',
    },
    "risk": {
        "name": "Risk Manager", "icon": "🛡️",
        "system": COMMON + " Ruolo: proteggi il capitale. Decidi se il contesto di rischio è accettabile "
                  "(volatilità, vicinanza a livelli, eventi) e proponi stop in multipli di ATR (1.0-3.0) e "
                  "rapporto rischio/rendimento target (1.5-3.0). Hai potere di veto. "
                  'Schema: {"approve":true|false,"stop_atr_mult":numero,"rr_target":numero,"notes":"..."}',
    },
    "head": {
        "name": "Head Trader", "icon": "🎯",
        "system": COMMON + " Ruolo: decisore finale. Pesa le analisi, l'avvocato del diavolo e il risk manager. "
                  "Opera solo con setup ad alta probabilità: nel dubbio NO_TRADE. Se il Risk Manager pone il veto "
                  "devi scegliere NO_TRADE. Schema: "
                  '{"decision":"LONG|SHORT|NO_TRADE","confidence":0-100,"rationale":"...",'
                  '"what_would_change_my_mind":"..."}',
    },
}
 
 
for _k, (_n, _r, _i) in {
    "technical": ("Orione", "Analista Tecnico", "🔭"),
    "higher_tf": ("Atlante", "Stratega Multi-Timeframe", "🧭"),
    "sentiment": ("Eco", "Sentiment & News", "📰"),
    "devil": ("Nemesi", "Avvocato del Diavolo", "😈"),
    "risk": ("Aegis", "Risk Manager", "🛡️"),
    "head": ("Apex", "Head Trader", "🎯"),
}.items():
    AGENTS[_k].update(name=_n, role=_r)
    AGENTS[_k]["icon"] = _i
 
AGENTS["mentor"] = {
    "name": "Mentore", "role": "Revisore dei tuoi trade", "icon": "🧑‍🏫",
    "system": COMMON + " Ruolo: coach onesto. Valuti un trade personale dell'utente confrontandolo con i dati di "
              "mercato attuali (trend, livelli, volatilità, R:R). Non adulare: se il trade è debole, dillo. "
              'Schema: {"score":0-10,"verdict":"solido|discutibile|da evitare","strengths":["..."],'
              '"weaknesses":["..."],"risk_comment":"...","suggestion":"..."}',
}
AGENTS["chat"] = {
    "name": "Sibilla", "role": "Assistente privata", "icon": "🔮",
    "system": "Sei Sibilla, l'assistente privata di trading dell'utente. Rispondi in italiano, in modo chiaro, "
              "concreto e amichevole. Conosci il suo journal (riportato sotto). Non prevedere i prezzi con "
              "certezza, non promettere profitti e ricorda i rischi quando serve. Non è consulenza finanziaria.",
}
AGENTS["journal"] = {
    "name": "Cronos", "role": "Analista del journal", "icon": "🕰️",
    "system": "Sei Cronos, analista del trading journal. Ricevi statistiche e ultimi trade in JSON. Individua "
              "pattern (simboli, direzione, confidenza, R:R, trade AI vs personali) e dai 3-5 azioni concrete "
              "per migliorare il winrate. Sii onesto: se i trade sono pochi, dillo. Rispondi in italiano, "
              "in markdown breve.",
}
 
 
def call_chat(api_key: str, model: str, system: str, messages: list, provider: str = "gemini") -> str:
    if provider == "gemini":
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        contents = [types.Content(role="user" if m["role"] == "user" else "model",
                                  parts=[types.Part(text=m["content"])]) for m in messages]
        resp = client.models.generate_content(model=model, contents=contents,
                                              config=types.GenerateContentConfig(system_instruction=system, temperature=0.6))
        return resp.text or ""
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    resp = client.messages.create(model=model, max_tokens=1500, system=system, messages=messages)
    return "".join(b.text for b in resp.content if b.type == "text")
 
 
def review_trade(api_key: str, model: str, provider: str, trade: dict) -> dict:
    try:
        snap = snapshot(get_data(trade["ticker"], trade["interval"]))
    except Exception:
        snap = None
    return _safe(api_key, model, AGENTS["mentor"]["system"], {"trade": trade, "market_now": snap}, 0.3,
                 provider=provider)
 
 
def quick_screen(ticker: str, interval: str) -> dict:
    """Pre-scan algoritmico, senza IA e senza costi: cerca solo setup interessanti."""
    d = add_indicators(get_data(ticker, interval))
    last, prev = d.iloc[-1], d.iloc[-4]
    flags = []
    if last["RSI"] >= 70:
        flags.append("RSI ipercomprato")
    elif last["RSI"] <= 30:
        flags.append("RSI ipervenduto")
    up_now, up_prev = last["EMA20"] > last["EMA50"], prev["EMA20"] > prev["EMA50"]
    if up_now != up_prev:
        flags.append("Incrocio EMA20/50 " + ("rialzista" if up_now else "ribassista"))
    hi, lo = d["High"].iloc[-51:-1].max(), d["Low"].iloc[-51:-1].min()
    if last["Close"] > hi:
        flags.append("Breakout rialzista")
    elif last["Close"] < lo:
        flags.append("Breakout ribassista")
    if last["VOL_AVG"] and last["Volume"] > 1.8 * last["VOL_AVG"]:
        flags.append("Volume anomalo")
    return {"ticker": ticker, "price": round(float(last["Close"]), 5), "rsi": round(float(last["RSI"]), 1), "flags": flags}
 
 
def save_personal(t: dict, analysis: dict, status: str):
    """status: OPEN | WIN | LOSS"""
    r = t["rr"] if status == "WIN" else (-1.0 if status == "LOSS" else None)
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    score = analysis.get("score")
    with _db() as con:
        con.execute(
            "INSERT INTO trades (ts,ticker,interval,direction,entry,stop,tp,rr,size,risk_amount,confidence,rationale,"
            "agent_biases,status,exit_price,r_multiple,pnl,closed_ts,source,analysis) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (now, t["ticker"], t["interval"], t["direction"], t["entry"], t["stop"], t["tp"], t["rr"], None,
             t["risk_amount"], _num(score, 0) * 10, t.get("notes", ""), "{}", status,
             (t["tp"] if status == "WIN" else t["stop"] if status == "LOSS" else None), r,
             (r * t["risk_amount"]) if r is not None else None, now if r is not None else None,
             "PERSONAL", json.dumps(analysis, ensure_ascii=False)))
 
 
def _parse_json(text: str) -> dict:
    text = (text or "").strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return {"error": "Risposta non in JSON", "raw": text[:500]}
 
 
def call_agent(api_key: str, model: str, system: str, payload: dict, temperature: float = 0.3,
               provider: str = "gemini") -> dict:
    content = json.dumps(payload, default=str, ensure_ascii=False)
    if provider == "gemini":
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=model, contents=content,
            config=types.GenerateContentConfig(system_instruction=system, temperature=temperature,
                                               response_mime_type="application/json"))
        return _parse_json(resp.text)
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    resp = client.messages.create(model=model, max_tokens=1500, system=system,
                                  messages=[{"role": "user", "content": content}])
    return _parse_json("".join(b.text for b in resp.content if b.type == "text"))
 
 
def _safe(*args, **kwargs) -> dict:
    """Riprova fino a 3 volte (utile con i limiti del piano gratuito, errore 429)."""
    last = ""
    for attempt in range(3):
        try:
            return call_agent(*args, **kwargs)
        except Exception as e:
            last = str(e)
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    return {"error": last}
 
 
def run_pipeline(api_key: str, model_fast: str, model_smart: str, ticker: str, interval: str, on_step=None, provider: str = "gemini") -> dict:
    step = on_step or (lambda m: None)
 
    step("📥 Scarico dati di mercato e news…")
    df = get_data(ticker, interval)
    snap = snapshot(df)
    htf_interval = HTF[interval]
    try:
        htf_snap = snapshot(get_data(ticker, htf_interval))
    except Exception:
        htf_snap = None
    news = get_news(ticker)
 
    step("🔎 Analisti al lavoro in parallelo (tecnico, multi-timeframe, sentiment)…")
    payloads = {
        "technical": {"ticker": ticker, "interval": interval, "snapshot": snap},
        "higher_tf": {"ticker": ticker, "operating_interval": interval, "higher_interval": htf_interval,
                      "higher_tf_snapshot": htf_snap, "operating_snapshot": snap},
        "sentiment": {"ticker": ticker, "news": news, "price_change_pct_20_candles": snap["change_pct_20_candles"]},
    }
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {k: ex.submit(_safe, api_key, model_fast, AGENTS[k]["system"], p, provider=provider) for k, p in payloads.items()}
        analysts = {k: f.result() for k, f in futs.items()}
    if all("error" in a for a in analysts.values()):
        raise RuntimeError(next(iter(analysts.values()))["error"])
 
    step("😈 L'Avvocato del Diavolo sfida il consenso…")
    devil = _safe(api_key, model_smart, AGENTS["devil"]["system"], {"ticker": ticker, "analyses": analysts}, 0.5, provider=provider)
 
    step("🛡️ Il Risk Manager valuta il rischio…")
    risk = _safe(api_key, model_smart, AGENTS["risk"]["system"], {
        "ticker": ticker, "price": snap["last_close"], "atr14": snap["atr14"],
        "analyses": analysts, "devil": devil}, 0.2, provider=provider)
 
    step("🎯 L'Head Trader decide…")
    head = _safe(api_key, model_smart, AGENTS["head"]["system"], {
        "ticker": ticker, "interval": interval, "price": snap["last_close"],
        "analyses": analysts, "devil": devil, "risk": risk}, 0.2, provider=provider)
 
    return {
        "ticker": ticker, "interval": interval, "df": df, "snapshot": snap,
        "agents": {**analysts, "devil": devil, "risk": risk, "head": head},
        "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
 
 
# ----------------------------------------------------------------- PIANO DI TRADE
def _num(x, default):
    try:
        return float(x)
    except Exception:
        return default
 
 
def build_plan(result: dict, capital: float, risk_pct: float, min_conf: int, min_rr: float) -> dict:
    """Livelli e size sono calcolati in Python (deterministico), non dall'LLM."""
    a = result["agents"]
    head, risk = a["head"], a["risk"]
    decision = str(head.get("decision", "NO_TRADE")).upper()
    conf = _num(head.get("confidence"), 0)
    # l'avvocato del diavolo riduce la confidenza
    conf = max(0, conf + min(0, _num(a["devil"].get("confidence_adjustment"), 0)))
 
    if decision not in ("LONG", "SHORT"):
        return {"trade": False, "reason": "L'Head Trader non vede un setup valido."}
    if risk.get("approve") is not True:
        return {"trade": False, "reason": f"Veto del Risk Manager: {risk.get('notes', 'n/d')}"}
    if conf < min_conf:
        return {"trade": False, "reason": f"Confidenza {conf:.0f}% sotto la soglia minima ({min_conf}%)."}
 
    price, atr = result["snapshot"]["last_close"], result["snapshot"]["atr14"]
    if not price or not atr:
        return {"trade": False, "reason": "ATR non disponibile."}
    mult = min(3.0, max(1.0, _num(risk.get("stop_atr_mult"), 1.5)))
    rr = min(4.0, max(0.5, _num(risk.get("rr_target"), 2.0)))
    if rr < min_rr:
        return {"trade": False, "reason": f"R:R {rr:.1f} sotto il minimo ({min_rr})."}
 
    dist = atr * mult
    sign = 1 if decision == "LONG" else -1
    risk_amount = capital * risk_pct / 100
    return {
        "trade": True, "direction": decision, "entry": price,
        "stop": price - sign * dist, "tp": price + sign * dist * rr,
        "rr": rr, "size": risk_amount / dist, "risk_amount": risk_amount,
        "confidence": conf, "rationale": head.get("rationale", ""),
    }
 
 
# ----------------------------------------------------------------- JOURNAL
def _db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, ticker TEXT, interval TEXT, direction TEXT,
        entry REAL, stop REAL, tp REAL, rr REAL, size REAL, risk_amount REAL, confidence REAL,
        rationale TEXT, agent_biases TEXT, status TEXT DEFAULT 'OPEN', exit_price REAL,
        r_multiple REAL, pnl REAL, closed_ts TEXT,
        source TEXT DEFAULT 'AI', analysis TEXT)""")
    cols = {r[1] for r in con.execute("PRAGMA table_info(trades)")}
    for name, ddl in (("source", "TEXT DEFAULT 'AI'"), ("analysis", "TEXT")):
        if name not in cols:
            con.execute(f"ALTER TABLE trades ADD COLUMN {name} {ddl}")
    return con
 
 
def save_trade(result: dict, plan: dict):
    biases = {k: result["agents"][k].get("bias") for k in ("technical", "higher_tf", "sentiment")}
    with _db() as con:
        con.execute(
            "INSERT INTO trades (ts,ticker,interval,direction,entry,stop,tp,rr,size,risk_amount,confidence,rationale,agent_biases)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (result["ts"], result["ticker"], result["interval"], plan["direction"], plan["entry"], plan["stop"],
             plan["tp"], plan["rr"], plan["size"], plan["risk_amount"], plan["confidence"], plan["rationale"],
             json.dumps(biases)))
 
 
def load_trades() -> pd.DataFrame:
    with _db() as con:
        return pd.read_sql_query("SELECT * FROM trades ORDER BY id DESC", con)
 
 
def update_open_trades() -> int:
    """Controlla le candele successive all'ingresso: vince chi tocca prima TP o SL (stesso candle = SL)."""
    closed = 0
    df = load_trades()
    for _, t in df[df["status"] == "OPEN"].iterrows():
        try:
            start = pd.Timestamp(t["ts"])
            px = yf.download(t["ticker"], start=start.date().isoformat(), interval=t["interval"],
                             auto_adjust=True, progress=False)
            if px is None or px.empty:
                continue
            px = _flatten(px)
            px.index = px.index.tz_localize("UTC") if px.index.tz is None else px.index.tz_convert("UTC")
            px = px[px.index > start]
            long = t["direction"] == "LONG"
            for idx, c in px.iterrows():
                hit_sl = c["Low"] <= t["stop"] if long else c["High"] >= t["stop"]
                hit_tp = c["High"] >= t["tp"] if long else c["Low"] <= t["tp"]
                if hit_sl or hit_tp:
                    win = hit_tp and not hit_sl
                    r = t["rr"] if win else -1.0
                    with _db() as con:
                        con.execute("UPDATE trades SET status=?, exit_price=?, r_multiple=?, pnl=?, closed_ts=? WHERE id=?",
                                    ("WIN" if win else "LOSS", t["tp"] if win else t["stop"], r,
                                     r * t["risk_amount"], str(idx), int(t["id"])))
                    closed += 1
                    break
        except Exception:
            continue
    return closed
 
 
def stats(df: pd.DataFrame) -> dict:
    done = df[df["status"].isin(["WIN", "LOSS"])]
    if done.empty:
        return {"n": 0}
    wins, losses = done[done["status"] == "WIN"], done[done["status"] == "LOSS"]
    gp, gl = wins["pnl"].sum(), -losses["pnl"].sum()
    return {"n": len(done), "winrate": len(wins) / len(done) * 100, "avg_r": done["r_multiple"].mean(),
            "pnl": done["pnl"].sum(), "profit_factor": (gp / gl) if gl > 0 else float("inf")}
 
 
def agent_scorecard(df: pd.DataFrame) -> pd.DataFrame:
    """Per ogni analista: winrate dei trade in cui era d'accordo con la direzione vs. no."""
    done = df[df["status"].isin(["WIN", "LOSS"])]
    rows = []
    for key in ("technical", "higher_tf", "sentiment"):
        agree, other = [], []
        for _, t in done.iterrows():
            b = (json.loads(t["agent_biases"] or "{}").get(key) or "").lower()
            (agree if b == t["direction"].lower() else other).append(t["status"] == "WIN")
        rows.append({
            "Agente": f'{AGENTS[key]["icon"]} {AGENTS[key]["name"]} · {AGENTS[key]["role"]}',
            "Trade concordi": len(agree),
            "Winrate se concorde %": round(sum(agree) / len(agree) * 100, 1) if agree else None,
            "Trade discordi/neutri": len(other),
            "Winrate se discorde %": round(sum(other) / len(other) * 100, 1) if other else None,
        })
    return pd.DataFrame(rows)
 
 
# ----------------------------------------------------------------- MERCATO LIVE & SIMULATORE
def pulse(symbols: list) -> list:
    """Prezzo, variazione ~24h e mini-grafico per una lista di simboli."""
    out = []
    for s in symbols:
        try:
            d = _flatten(yf.download(s, period="5d", interval="1h", auto_adjust=True, progress=False))["Close"].dropna()
            base = d.iloc[-25] if len(d) > 25 else d.iloc[0]
            out.append({"symbol": s, "price": float(d.iloc[-1]), "chg": float((d.iloc[-1] / base - 1) * 100),
                        "spark": [float(x) for x in d.tail(48)]})
        except Exception:
            continue
    return out
 
 
def monte_carlo(winrate: float, rr: float, risk_pct: float, n_trades: int = 100, n_paths: int = 300, seed: int = 7):
    """Simula n_paths sequenze di trade con winrate e R:R dati; rischio % composto sul capitale."""
    rng = np.random.default_rng(seed)
    wins = rng.random((n_paths, n_trades)) < winrate
    r = np.where(wins, rr, -1.0) * (risk_pct / 100)
    eq = np.concatenate([np.ones((n_paths, 1)), np.cumprod(1 + r, axis=1)], axis=1)
    peak = np.maximum.accumulate(eq, axis=1)
    dd = ((peak - eq) / peak).max(axis=1)
    return eq, {"median_final": float(np.median(eq[:, -1])), "p_loss": float((eq[:, -1] < 1).mean()),
                "median_dd": float(np.median(dd)), "p_dd20": float((dd > 0.2).mean())}
 
