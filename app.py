import html
import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import core

st.set_page_config(page_title="RADAR · Trading Desk", page_icon="📡", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""<style>
:root{--bg:#070b1a;--card:rgba(255,255,255,.055);--line:rgba(255,255,255,.11);--txt:#e8ecf8;--mute:#98a2c3;
--v:#7c5cff;--m:#00e0b8;--p:#ff5c8a;--a:#ffb547}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}
html,body,.stApp{background:var(--bg)!important;color:var(--txt)}
.stApp{background:radial-gradient(900px 520px at 0% -5%,rgba(124,92,255,.38),transparent 60%),
 radial-gradient(800px 500px at 100% 0%,rgba(0,224,184,.2),transparent 55%),
 radial-gradient(700px 500px at 50% 115%,rgba(255,92,138,.16),transparent 60%),var(--bg)!important}
header[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="collapsedControl"],footer{display:none!important}
.block-container{max-width:1380px;padding-top:1.4rem}
.stApp p,.stApp label,.stApp li,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp span,.stApp small,.stApp td,
.stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stWidgetLabel"] *,.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricLabel"] *,.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stAlert"] *{color:var(--txt)!important}
.stApp .mute,.stApp .mute *{color:var(--mute)!important}
.stApp .up{color:#4ade80!important}.stApp .down{color:#f87171!important}
.stApp input,.stApp textarea{background:transparent!important;color:var(--txt)!important}
.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="textarea"],.stApp [data-baseweb="select"]>div{
 background:rgba(255,255,255,.07)!important;border:1px solid var(--line)!important;border-radius:12px!important}
.stApp [data-baseweb="select"] *{color:var(--txt)!important}
.stApp [data-baseweb="tag"]{background:rgba(124,92,255,.4)!important}
.stApp .stButton>button,.stApp .stFormSubmitButton>button{border-radius:12px;border:1px solid var(--line);
 background:rgba(255,255,255,.07);color:var(--txt)!important;transition:.2s}
.stApp .stButton>button:hover{transform:translateY(-2px);border-color:var(--v);box-shadow:0 8px 24px rgba(124,92,255,.4)}
.stApp .stButton>button[kind="primary"],.stApp .stFormSubmitButton>button{background:linear-gradient(120deg,var(--v),var(--m));
 border:none;color:#06101a!important;font-weight:700}
.stApp .stButton>button p,.stApp .stFormSubmitButton>button p{color:inherit!important}
.stTabs [data-baseweb="tab-list"]{gap:8px;border-bottom:none;flex-wrap:wrap}
.stTabs [data-baseweb="tab"]{height:auto;padding:10px 18px;border-radius:14px;background:var(--card);border:1px solid var(--line);transition:.2s}
.stTabs [data-baseweb="tab"]:hover{transform:translateY(-2px);border-color:var(--v)}
.stTabs [aria-selected="true"]{background:linear-gradient(120deg,rgba(124,92,255,.7),rgba(0,224,184,.5))!important;border-color:transparent}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none}
.stApp [data-testid="stExpander"],.stApp [data-testid="stAlert"],.stApp [data-testid="stChatMessage"],.stApp div[data-testid="stMetric"]{
 background:var(--card)!important;border:1px solid var(--line)!important;border-radius:16px}
.stApp div[data-testid="stMetric"]{padding:12px 16px}
.hero{padding:26px 30px;border-radius:24px;margin-bottom:16px;border:1px solid var(--line);
 background:linear-gradient(120deg,rgba(124,92,255,.32),rgba(0,224,184,.16) 60%,rgba(255,92,138,.14))}
.hero-top{display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px}
.hero h1{margin:0;font-size:2.6rem;font-weight:800;letter-spacing:1px;background:linear-gradient(90deg,#fff,#b8a8ff 45%,#00e0b8);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.live{padding:5px 14px;border-radius:999px;font-size:.75rem;font-weight:700;background:rgba(0,224,184,.16);border:1px solid rgba(0,224,184,.4)}
.live i{display:inline-block;width:8px;height:8px;border-radius:50%;background:#00e0b8;margin-right:7px;animation:pulse 1.6s infinite}
.card{padding:15px 18px;border-radius:18px;background:var(--card);border:1px solid var(--line);backdrop-filter:blur(8px);
 transition:.25s;margin-bottom:12px}
.card:hover{transform:translateY(-3px);border-color:rgba(124,92,255,.65);box-shadow:0 12px 32px rgba(0,0,0,.4)}
.kpi .v{font-size:1.9rem;font-weight:800;line-height:1.2}.kpi .l{font-size:.75rem;text-transform:uppercase;letter-spacing:.09em}
.big{font-size:1.45rem;font-weight:800}
.agent{display:flex;gap:12px;align-items:center}
.avatar{min-width:44px;height:44px;border-radius:13px;display:grid;place-items:center;font-size:23px;
 background:linear-gradient(135deg,var(--v),var(--m))}
.pill{display:inline-block;padding:2px 11px;border-radius:999px;font-size:.75rem;font-weight:700;margin:2px 3px 2px 0}
.stApp .pill.long{background:rgba(34,197,94,.2);color:#4ade80!important}
.stApp .pill.short{background:rgba(239,68,68,.2);color:#f87171!important}
.stApp .pill.neutral{background:rgba(148,163,184,.18);color:#cbd5e1!important}
.bar{height:8px;border-radius:99px;background:rgba(255,255,255,.1);margin:10px 0 5px;overflow:hidden}
.bar>div{height:100%;border-radius:99px;background:linear-gradient(90deg,var(--v),var(--m))}
.bar.pos>div{background:linear-gradient(90deg,#f87171,#ffb547,#4ade80)}
.flow{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:8px 0 16px}
.flow .step{padding:8px 14px;border-radius:12px;background:var(--card);border:1px solid var(--line);font-weight:600}
.stApp iframe{border-radius:16px}
.tbl{width:100%;border-collapse:collapse;font-size:.86rem}
.tbl th{text-align:left;color:var(--mute);font-weight:600;padding:8px 10px;border-bottom:1px solid var(--line)}
.tbl td{padding:8px 10px;border-bottom:1px solid rgba(255,255,255,.05)}
.tbl tr:hover td{background:rgba(124,92,255,.14)}
</style>""", unsafe_allow_html=True)

AGENT_DESC = {
    "technical": "Legge trend, momentum, volatilità e livelli chiave sul timeframe operativo.",
    "higher_tf": "Controlla il trend del timeframe superiore: opera solo se sei allineato.",
    "sentiment": "Legge le notizie recenti e individua catalizzatori e rischi evento.",
    "devil": "Attacca il consenso degli analisti e cerca ciò che nessuno ha considerato.",
    "risk": "Protegge il capitale: ha potere di veto e propone stop e R:R.",
    "head": "Decisore finale: LONG, SHORT o NO TRADE. Nel dubbio, non opera.",
    "mentor": "Valuta i tuoi trade personali senza sconti, con voto e suggerimenti.",
    "chat": "La tua assistente privata: risponde a domande e conosce il tuo journal.",
    "journal": "Studia lo storico dei trade e ti dice cosa migliorare per alzare il winrate.",
}


# ------------------------------------------------------------ HELPER
def _secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


def esc(x):
    return html.escape(str(x))


def pill(text):
    cls = {"long": "long", "short": "short"}.get(str(text).lower(), "neutral")
    return f'<span class="pill {cls}">{esc(str(text).upper())}</span>'


def px(v):
    return f"{v:,.2f}" if abs(v) >= 100 else f"{v:.5g}"


def table(df):
    st.markdown('<div class="card" style="overflow-x:auto">'
                + df.to_html(index=False, border=0, classes="tbl", na_rep="—", escape=True).replace("\n", "") + "</div>",
                unsafe_allow_html=True)


def fmt(x, lvl=0):
    pad = "  " * lvl
    if isinstance(x, dict):
        return "\n".join(f"{pad}- **{k}**:\n{fmt(v, lvl + 1)}" if isinstance(v, (dict, list)) else f"{pad}- **{k}**: {v}"
                         for k, v in x.items())
    if isinstance(x, list):
        return "\n".join(f"{pad}- {fmt(i, lvl + 1).strip() if isinstance(i, (dict, list)) else i}" for i in x) or f"{pad}- —"
    return f"{pad}- {x}"


def bullets(x):
    x = [x] if isinstance(x, str) else (x or [])
    return "\n".join(f"- {i}" for i in x) or "- n/d"


def agent_card(key):
    a = core.AGENTS[key]
    st.markdown(f'<div class="card agent"><div class="avatar">{a["icon"]}</div>'
                f'<div><b>{a["name"]}</b> <span class="mute">· {a["role"]}</span><br>'
                f'<span class="mute">{AGENT_DESC[key]}</span></div></div>', unsafe_allow_html=True)


def kpi(label, value, sub="", cls=""):
    return f'<div class="card kpi"><div class="l mute">{label}</div><div class="v {cls}">{value}</div><div class="mute">{sub}</div></div>'


def style(fig, h=300):
    fig.update_layout(template="plotly_dark", height=h, margin=dict(l=0, r=0, t=10, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def plot(fig, key):
    st.plotly_chart(fig, theme=None, key=key)

TV_INTERVAL = {"5m": "5", "15m": "15", "30m": "30", "1h": "60", "1d": "D"}
TV_MAP = {"GC=F": "COMEX:GC1!", "SI=F": "COMEX:SI1!", "CL=F": "NYMEX:CL1!", "NG=F": "NYMEX:NG1!",
          "ES=F": "CME_MINI:ES1!", "NQ=F": "CME_MINI:NQ1!", "^GSPC": "SP:SPX", "^IXIC": "NASDAQ:IXIC",
          "^DJI": "DJ:DJI", "^GDAXI": "XETR:DAX", "^FTSE": "FTSE:UKX"}


def to_tv(sym):
    """Converte un simbolo Yahoo Finance nel formato TradingView (se contiene ':' resta com'è)."""
    s = sym.strip()
    if ":" in s:
        return s
    if s in TV_MAP:
        return TV_MAP[s]
    if s.endswith("-USD"):
        return f"BINANCE:{s[:-4]}USDT"
    if s.endswith("=X"):
        return f"FX:{s[:-2]}"
    if s.endswith(".MI"):
        return f"MIL:{s[:-3]}"
    return s


def tv_embed(script, config, height):
    components.html(
        '<div class="tradingview-widget-container" style="height:100%;width:100%">'
        '<div class="tradingview-widget-container__widget" style="height:100%;width:100%"></div>'
        f'<script type="text/javascript" src="https://s3.tradingview.com/external-embedding/{script}.js" async>'
        f'{json.dumps(config)}</script></div><style>html,body{{height:100%;margin:0}}</style>', height=height)


def tv_chart(sym, interval="1h", height=640):
    tv_embed("embed-widget-advanced-chart", {
        "autosize": True, "symbol": to_tv(sym), "interval": TV_INTERVAL.get(interval, "60"),
        "timezone": "Europe/Rome", "theme": "dark", "style": "1", "locale": "it",
        "backgroundColor": "rgba(11,16,32,1)", "gridColor": "rgba(255,255,255,0.06)",
        "allow_symbol_change": True, "withdateranges": True, "save_image": True, "calendar": False,
        "support_host": "https://www.tradingview.com"}, height)


def tv_tape(symbols):
    tv_embed("embed-widget-ticker-tape", {
        "symbols": [{"proName": to_tv(s), "title": s.replace("-USD", "").replace("=X", "").replace("=F", "")} for s in symbols],
        "showSymbolLogo": True, "colorTheme": "dark", "isTransparent": True, "displayMode": "adaptive", "locale": "it"}, 78)


def spark(vals, up):
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i * 100 / (len(vals) - 1):.1f},{28 - (v - lo) / rng * 26:.1f}" for i, v in enumerate(vals))
    c = "#4ade80" if up else "#f87171"
    return f'<svg viewBox="0 0 100 30" preserveAspectRatio="none" style="width:100%;height:36px"><polyline fill="none" stroke="{c}" stroke-width="1.6" points="{pts}"/></svg>'


@st.cache_data(ttl=60, show_spinner=False)
def cached_pulse(symbols: tuple):
    return core.pulse(list(symbols))


@st.fragment(run_every="60s")
def market_strip(symbols):
    data = cached_pulse(tuple(symbols))
    if not data:
        st.info("Nessun dato di mercato disponibile al momento.")
        return
    for col, d in zip(st.columns(len(data)), data):
        up = d["chg"] >= 0
        col.markdown(f'<div class="card"><div class="mute">{esc(d["symbol"])}</div><div class="big">{px(d["price"])}</div>'
                     f'<div class="{"up" if up else "down"}">{"▲" if up else "▼"} {d["chg"]:+.2f}% · 24h</div>'
                     f'{spark(d["spark"], up)}</div>', unsafe_allow_html=True)


def journal_context(df):
    if df.empty:
        return "Il journal è ancora vuoto."
    cols = ["ticker", "direction", "source", "rr", "confidence", "status", "r_multiple"]
    return json.dumps({"stats": core.stats(df), "ultimi_trade": df.head(25)[cols].to_dict("records")},
                      default=str, ensure_ascii=False)


# ------------------------------------------------------------ HERO + NAV
chips = "".join(f'<span class="pill neutral">{a["icon"]} {a["name"]}</span>' for a in core.AGENTS.values())
st.markdown(f'<div class="hero"><div class="hero-top"><div><h1><span style="-webkit-text-fill-color:initial">📡</span> RADAR</h1>'
            f'<div class="mute" style="margin-top:4px">Trading Desk · un team di {len(core.AGENTS)} agenti IA al tuo servizio</div></div>'
            f'<div class="live"><i></i>MERCATO LIVE</div></div><div style="margin-top:14px">{chips}</div></div>',
            unsafe_allow_html=True)

tape_slot = st.container()

t_home, t_live, t_radar, t_mine, t_chat, t_journal, t_tools, t_team, t_set = st.tabs(
    ["🏠 Dashboard", "📈 Grafico live", "📡 Radar AI", "🧾 I miei trade", "🔮 Chat privata", "📒 Journal", "🧮 Strumenti", "👥 Team", "⚙️ Impostazioni"])

# ------------------------------------------------------------ IMPOSTAZIONI (eseguita per prima: servono i valori)
with t_set:
    s1, s2 = st.columns(2)
    with s1:
        st.markdown("#### 🔑 Motore IA")
        provider = st.radio("Provider", ["Gemini (gratis, con limiti)", "Claude (a pagamento)"], horizontal=True)
        is_gemini = provider.startswith("Gemini")
        if is_gemini:
            api_key = st.text_input("Gemini API key", value=_secret("GEMINI_API_KEY"), type="password")
            d_fast = d_smart = _secret("GEMINI_MODEL", "gemini-flash-lite-latest")
        else:
            api_key = st.text_input("Anthropic API key", value=_secret("ANTHROPIC_API_KEY"), type="password")
            d_fast, d_smart = _secret("MODEL_FAST", "claude-haiku-5-5"), _secret("MODEL_SMART", "claude-sonnet-5-5")
        model_fast = st.text_input("Modello analisti", value=d_fast, key=f"fast_{is_gemini}",
                                   help="Con Gemini usa il nome esatto che vedi in Google AI Studio.")
        model_smart = st.text_input("Modello decisori e chat", value=d_smart, key=f"smart_{is_gemini}")
        prov = "gemini" if is_gemini else "claude"
        if st.button("🔌 Testa la connessione"):
            try:
                with st.spinner("Test in corso…"):
                    core.call_chat(api_key, model_fast, "Rispondi solo con la parola: ok",
                                   [{"role": "user", "content": "ping"}], prov)
                st.success("Connessione riuscita ✅")
            except Exception as e:
                st.error(f"Non funziona: {e}")
    with s2:
        st.markdown("#### 🎚️ Gestione del rischio")
        capital = st.number_input("Capitale (€)", min_value=100.0, value=10000.0, step=500.0)
        risk_pct = st.slider("Rischio per trade (%)", 0.1, 3.0, 1.0, 0.1)
        min_conf = st.slider("Confidenza minima per operare (%)", 40, 95, 65, 5)
        min_rr = st.slider("R:R minimo", 1.0, 3.0, 1.5, 0.1)
        watchlist = st.text_input("Watchlist (separata da virgole)", "BTC-USD, ETH-USD, EURUSD=X, GC=F, AAPL")
    st.caption("Non è consulenza finanziaria. Valida tutto in paper trading prima di usare soldi veri.")

wl_syms = [x.strip() for x in watchlist.split(",") if x.strip()][:6]
trades_all = core.load_trades()


# ------------------------------------------------------------ RADAR: helper di visualizzazione
def run_desk(sym, interval, log):
    res = core.run_pipeline(api_key, model_fast, model_smart, sym, interval, on_step=log, provider=prov)
    res["plan"] = core.build_plan(res, capital, risk_pct, min_conf, min_rr)
    return res


def candle_chart(res, plan=None):
    d = core.add_indicators(res["df"]).tail(120)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"], name="Prezzo",
                                   increasing_line_color="#00e0b8", decreasing_line_color="#ff5c8a"))
    for n, col in ((20, "#ffb547"), (50, "#7c5cff"), (200, "#e879f9")):
        fig.add_trace(go.Scatter(x=d.index, y=d[f"EMA{n}"], name=f"EMA{n}", line=dict(width=1.2, color=col)))
    if plan and plan.get("trade"):
        for label, y, color in (("Entry", plan["entry"], "#94a3b8"), ("Stop", plan["stop"], "#ff5c8a"), ("TP", plan["tp"], "#00e0b8")):
            fig.add_hline(y=y, line_dash="dash", line_color=color, annotation_text=label)
    fig.update_layout(xaxis_rangeslider_visible=False)
    return style(fig, 470)


def gauge(value):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=value, number={"suffix": "%"},
                                 title={"text": "Confidenza"},
                                 gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#00e0b8"},
                                        "bgcolor": "rgba(255,255,255,.06)", "borderwidth": 0,
                                        "threshold": {"line": {"color": "#ff5c8a", "width": 3}, "value": min_conf}}))
    return style(fig, 210)


def vote_board(res):
    for col, key in zip(st.columns(3), ("technical", "higher_tf", "sentiment")):
        a, d = core.AGENTS[key], res["agents"][key]
        conf = core._num(d.get("confidence"), 0)
        col.markdown(f'<div class="card"><div class="agent"><div class="avatar">{a["icon"]}</div><div><b>{a["name"]}</b>'
                     f'<br>{pill(d.get("bias") or "n/d")}</div></div><div class="bar"><div style="width:{conf}%"></div></div>'
                     f'<div class="mute">confidenza {conf:.0f}%</div></div>', unsafe_allow_html=True)


def show_result(res, k):
    plan, head = res["plan"], res["agents"]["head"]
    g, info = st.columns([1, 2])
    with g:
        plot(gauge(plan.get("confidence", core._num(head.get("confidence"), 0))), f"g_{k}")
    with info:
        if plan.get("trade"):
            st.markdown(f'{pill(plan["direction"])} <b style="font-size:1.3rem">{esc(res["ticker"])}</b>', unsafe_allow_html=True)
            m = st.columns(4)
            m[0].metric("Entry", px(plan["entry"]))
            m[1].metric("Stop", px(plan["stop"]))
            m[2].metric("Take profit", px(plan["tp"]))
            m[3].metric("R:R", f"{plan['rr']:.1f}")
            st.caption(f"Size: {plan['size']:.4g} unità · rischio {plan['risk_amount']:.2f} €")
            st.write(plan["rationale"])
            if st.button("📝 Registra nel journal (paper trade)", key=f"save_{k}"):
                core.save_trade(res, plan)
                st.toast("Trade registrato ✅")
        else:
            st.markdown(f'{pill("no trade")} <b style="font-size:1.3rem">{esc(res["ticker"])}</b>', unsafe_allow_html=True)
            st.info(plan.get("reason"))
            if head.get("rationale"):
                st.write(head["rationale"])
    vote_board(res)
    plot(candle_chart(res, plan), f"c_{k}")
    st.markdown("**📺 TradingView · tempo reale**")
    tv_chart(res["ticker"], res["interval"], 480)
    for key in ("technical", "higher_tf", "sentiment", "devil", "risk", "head"):
        a, data = core.AGENTS[key], res["agents"][key]
        badge = data.get("bias") or data.get("decision") or ("approvato" if data.get("approve") else "")
        with st.expander(f"{a['icon']} {a['name']} · {a['role']}  —  {badge}"):
            st.markdown(fmt(data))


# ------------------------------------------------------------ 1. DASHBOARD
with t_home:
    st.markdown("#### 🌍 Mercati live")
    market_strip(wl_syms)
    done_all = trades_all[trades_all["status"].isin(["WIN", "LOSS"])]
    s = core.stats(trades_all)
    k = st.columns(5)
    k[0].markdown(kpi("Winrate", f"{s['winrate']:.1f}%" if s["n"] else "—", f"{s['n']} trade chiusi"), unsafe_allow_html=True)
    pnl = s.get("pnl", 0)
    k[1].markdown(kpi("P&L", f"{pnl:+.0f} €" if s["n"] else "—", "totale", "up" if pnl >= 0 else "down"), unsafe_allow_html=True)
    k[2].markdown(kpi("R medio", f"{s['avg_r']:.2f}" if s["n"] else "—", "expectancy"), unsafe_allow_html=True)
    k[3].markdown(kpi("Posizioni aperte", int((trades_all["status"] == "OPEN").sum()), "da monitorare"), unsafe_allow_html=True)
    k[4].markdown(kpi("Segnali AI", int((trades_all["source"] == "AI").sum()), "registrati"), unsafe_allow_html=True)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("#### 📈 Curva dei profitti")
        if done_all.empty:
            st.info("Appena chiudi i primi trade vedrai qui la tua curva.")
        else:
            y = done_all.sort_values("id")["pnl"].cumsum()
            fig = go.Figure(go.Scatter(x=list(range(1, len(y) + 1)), y=y, mode="lines+markers", fill="tozeroy",
                                       line=dict(color="#00e0b8", width=3), fillcolor="rgba(0,224,184,.12)",
                                       hovertemplate="Trade %{x}<br>P&L cumulato %{y:.2f} €<extra></extra>"))
            plot(style(fig, 280), "home_eq")
    with c2:
        st.markdown("#### 🚀 Ultimo segnale")
        last = (st.session_state.get("results") or [None])[0]
        if last:
            p = last["plan"]
            st.markdown(f'<div class="card">{pill(p.get("direction", "no trade"))} <b>{esc(last["ticker"])}</b> · {last["interval"]}'
                        f'<div class="mute" style="margin-top:6px">{esc(p.get("rationale") or p.get("reason", ""))}</div></div>',
                        unsafe_allow_html=True)
        elif not api_key:
            st.markdown('<div class="card"><b>👋 Benvenuto!</b><div class="mute">1. Apri ⚙️ Impostazioni e inserisci la chiave<br>'
                        '2. Premi “Testa la connessione”<br>3. Vai su 📡 Radar AI e avvia il desk</div></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="card">Nessun segnale ancora: vai su <b>📡 Radar AI</b> e avvia il desk.</div>', unsafe_allow_html=True)
    if not trades_all.empty:
        st.markdown("#### 🕘 Ultimi trade")
        rec = trades_all.head(5)[["ts", "ticker", "direction", "source", "rr", "status"]].copy()
        rec["ts"] = rec["ts"].str[:16].str.replace("T", " ")
        table(rec)

# ------------------------------------------------------------ GRAFICO LIVE (TradingView)
with tape_slot:
    if wl_syms:
        tv_tape(wl_syms)

with t_live:
    st.markdown("#### 📈 Grafico TradingView in tempo reale")
    lp = st.pills("Preferiti", wl_syms, key="live_pill")
    l1, l2 = st.columns([3, 1])
    live_in = l1.text_input("Simbolo (Yahoo, oppure TradingView come NASDAQ:AAPL)", wl_syms[0] if wl_syms else "BTC-USD", key="live_sym")
    live_tf = l2.selectbox("Timeframe", ["5m", "15m", "30m", "1h", "1d"], index=3, key="live_tf")
    live_sym = (lp or live_in).strip()
    st.caption(f"Simbolo TradingView: {to_tv(live_sym)} · puoi cambiare simbolo anche dentro al grafico, disegnare e aggiungere indicatori.")
    tv_chart(live_sym, live_tf, 740)

# ------------------------------------------------------------ 2. RADAR AI
with t_radar:
    c1, c2 = st.columns([1, 3])
    interval = c1.selectbox("Timeframe", ["5m", "15m", "30m", "1h", "1d"], index=3)
    mode = c2.radio("Modalità", ["Singolo asset", "Scanner watchlist"], horizontal=True)

    if mode == "Singolo asset":
        quick = st.pills("Preferiti", wl_syms, key="pill_sym")
        ticker_in = st.text_input("Oppure scrivi un simbolo", "BTC-USD", help="Formato Yahoo Finance: BTC-USD, EURUSD=X, AAPL, ^GSPC, GC=F")
        if st.button("🚀 Avvia il desk", type="primary"):
            if not api_key:
                st.error("Inserisci la API key in ⚙️ Impostazioni.")
            else:
                try:
                    with st.status("Il team sta lavorando…", expanded=True) as status:
                        res = run_desk((quick or ticker_in).strip(), interval, st.write)
                        status.update(label="Analisi completata", state="complete")
                    st.session_state["results"] = [res]
                except Exception as e:
                    st.error(f"Errore: {e}")
    else:
        st.caption("Il pre-scan usa solo indicatori (gratis, niente IA). Gli agenti analizzano solo gli asset che scegli.")
        if st.button("🔍 Pre-scan gratuito della watchlist"):
            rows = []
            for sym in wl_syms:
                try:
                    rows.append(core.quick_screen(sym, interval))
                except Exception:
                    rows.append({"ticker": sym, "price": None, "rsi": None, "flags": ["dati non disponibili"]})
            st.session_state["screen"] = rows
        rows = st.session_state.get("screen")
        if rows:
            table(pd.DataFrame([{**r, "flags": ", ".join(r["flags"]) or "—"} for r in rows]))
            cands = [r["ticker"] for r in rows if r["flags"] and r["flags"] != ["dati non disponibili"]]
            pick = st.multiselect("Da far analizzare agli agenti (6 chiamate IA ciascuno)", [r["ticker"] for r in rows], default=cands[:3])
            if st.button("🚀 Analizza i selezionati", type="primary") and pick:
                if not api_key:
                    st.error("Inserisci la API key in ⚙️ Impostazioni.")
                else:
                    results = []
                    with st.status("Il team sta lavorando…", expanded=True) as status:
                        for sym in pick:
                            st.write(f"**{sym}**")
                            try:
                                results.append(run_desk(sym, interval, st.write))
                            except Exception as e:
                                st.write(f"❌ {sym}: {e}")
                        status.update(label="Scansione completata", state="complete")
                    st.session_state["results"] = results

    results = st.session_state.get("results", [])
    for i, res in enumerate(results):
        with st.expander(f"{res['ticker']} · {res['interval']} — {res['plan'].get('direction', 'NO TRADE')}", expanded=len(results) == 1):
            show_result(res, i)

# ------------------------------------------------------------ 3. I MIEI TRADE
with t_mine:
    agent_card("mentor")
    with st.form("personal"):
        a1, a2, a3, a4 = st.columns(4)
        p_ticker = a1.text_input("Simbolo", "BTC-USD")
        p_dir = a2.selectbox("Direzione", ["LONG", "SHORT"])
        p_int = a3.selectbox("Timeframe", ["5m", "15m", "30m", "1h", "1d"], index=3)
        p_status = a4.selectbox("Stato", ["Aperto", "Chiuso in profitto", "Chiuso in perdita"])
        b1, b2, b3, b4 = st.columns(4)
        p_entry = b1.number_input("Entry", value=0.0, format="%.5f")
        p_stop = b2.number_input("Stop loss", value=0.0, format="%.5f")
        p_tp = b3.number_input("Take profit", value=0.0, format="%.5f")
        p_risk = b4.number_input("Rischio (€)", min_value=0.0, value=float(capital * risk_pct / 100))
        p_notes = st.text_area("Perché hai preso questo trade? (facoltativo)")
        submitted = st.form_submit_button("🧑‍🏫 Fai analizzare a Mentore")

    if submitted:
        long = p_dir == "LONG"
        ok = p_entry > 0 and ((p_stop < p_entry < p_tp) if long else (p_tp < p_entry < p_stop))
        if not api_key:
            st.error("Inserisci la API key in ⚙️ Impostazioni.")
        elif not ok:
            st.error("Controlla i livelli: per un LONG serve stop < entry < take profit (al contrario per uno SHORT).")
        else:
            t = {"ticker": p_ticker.strip(), "interval": p_int, "direction": p_dir, "entry": p_entry, "stop": p_stop,
                 "tp": p_tp, "rr": round(abs(p_tp - p_entry) / abs(p_entry - p_stop), 2), "risk_amount": p_risk, "notes": p_notes}
            with st.spinner("Mentore sta studiando il tuo trade…"):
                an = core.review_trade(api_key, model_smart, prov, t)
            st.session_state["review"] = {"trade": t, "analysis": an,
                                          "status": {"Aperto": "OPEN", "Chiuso in profitto": "WIN", "Chiuso in perdita": "LOSS"}[p_status]}

    rv = st.session_state.get("review")
    if rv:
        t, an = rv["trade"], rv["analysis"]
        if "error" in an:
            st.error(an["error"])
        else:
            m = st.columns(3)
            m[0].metric("Voto", f"{an.get('score', '?')}/10")
            m[1].metric("R:R", t["rr"])
            m[2].metric("Verdetto", str(an.get("verdict", "")).capitalize())
            l, r = st.columns(2)
            l.markdown("**✅ Punti di forza**\n" + bullets(an.get("strengths")))
            r.markdown("**⚠️ Punti deboli**\n" + bullets(an.get("weaknesses")))
            st.markdown(f"**🛡️ Rischio:** {an.get('risk_comment', '')}")
            st.markdown(f"**💡 Suggerimento:** {an.get('suggestion', '')}")
            if st.button("💾 Salva nel journal"):
                core.save_personal(t, an, rv["status"])
                st.toast("Salvato nel journal ✅")

    st.markdown("#### 📌 Posizioni aperte")
    open_df = trades_all[trades_all["status"] == "OPEN"]
    if open_df.empty:
        st.caption("Nessuna posizione aperta.")
    else:
        prices = {p["symbol"]: p["price"] for p in cached_pulse(tuple(sorted(set(open_df["ticker"]))))}
        for col, (_, t) in zip(st.columns(3) * len(open_df), open_df.iterrows()):
            now, long = prices.get(t["ticker"]), t["direction"] == "LONG"
            risk_d, span = abs(t["entry"] - t["stop"]), abs(t["tp"] - t["stop"])
            if now and risk_d and span:
                r_now = ((now - t["entry"]) if long else (t["entry"] - now)) / risk_d
                prog = min(1, max(0, ((now - t["stop"]) if long else (t["stop"] - now)) / span))
                live = f'<div class="bar pos"><div style="width:{prog * 100:.0f}%"></div></div>' \
                       f'<div class="{"up" if r_now >= 0 else "down"}">{r_now:+.2f} R · prezzo {px(now)}</div>'
            else:
                live = '<div class="mute">prezzo non disponibile</div>'
            col.markdown(f'<div class="card"><b>{esc(t["ticker"])}</b> {pill(t["direction"])}'
                         f'<span class="pill neutral">{"AI" if t["source"] == "AI" else "Personale"}</span>'
                         f'<div class="mute">Stop {px(t["stop"])} · Entry {px(t["entry"])} · TP {px(t["tp"])}</div>{live}</div>',
                         unsafe_allow_html=True)

# ------------------------------------------------------------ 4. CHAT PRIVATA
with t_chat:
    agent_card("chat")
    st.caption("Conversazione privata: resta solo in questa sessione e non viene salvata. Sibilla conosce il tuo journal.")
    st.session_state.setdefault("chat", [])
    prompts = ["Riassumi il mio journal", "Come calcolo la size di una posizione?", "Cos'è il R:R e perché conta?", "Come gestisco una serie di perdite?"]
    for col, ptxt in zip(st.columns(len(prompts)), prompts):
        if col.button(ptxt, key=f"qp_{ptxt}"):
            st.session_state["pending"] = ptxt
    if st.button("🗑️ Nuova conversazione"):
        st.session_state["chat"] = []
        st.rerun()
    for m in st.session_state["chat"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    q = st.chat_input("Scrivi a Sibilla…") or st.session_state.pop("pending", None)
    if q:
        if not api_key:
            st.error("Inserisci la API key in ⚙️ Impostazioni.")
        else:
            st.session_state["chat"].append({"role": "user", "content": q})
            with st.chat_message("user"):
                st.markdown(q)
            with st.chat_message("assistant"):
                try:
                    hist = st.session_state["chat"][-20:]
                    if hist[0]["role"] != "user":
                        hist = hist[1:]
                    system = core.AGENTS["chat"]["system"] + "\n\nJournal dell'utente:\n" + journal_context(trades_all)
                    with st.spinner("Sibilla sta pensando…"):
                        ans = core.call_chat(api_key, model_smart, system, hist, prov)
                except Exception as e:
                    ans = f"Errore: {e}"
                st.markdown(ans)
            st.session_state["chat"].append({"role": "assistant", "content": ans})

# ------------------------------------------------------------ 5. JOURNAL
with t_journal:
    j1, j2 = st.columns([1, 3])
    if j1.button("🔄 Aggiorna trade aperti"):
        st.toast(f"{core.update_open_trades()} trade chiusi")
    src = j2.radio("Mostra", ["Tutti", "AI", "Personali"], horizontal=True)
    view = trades_all if src == "Tutti" else trades_all[trades_all["source"] == ("AI" if src == "AI" else "PERSONAL")]
    s = core.stats(view)
    if s["n"] == 0:
        st.info("Ancora nessun trade chiuso. Registra trade dal Radar o dai tuoi trade, poi aggiorna qui.")
    else:
        k = st.columns(4)
        k[0].markdown(kpi("Winrate", f"{s['winrate']:.1f}%"), unsafe_allow_html=True)
        k[1].markdown(kpi("Trade chiusi", s["n"]), unsafe_allow_html=True)
        k[2].markdown(kpi("R medio", f"{s['avg_r']:.2f}"), unsafe_allow_html=True)
        k[3].markdown(kpi("P&L", f"{s['pnl']:+.2f} €", cls="up" if s["pnl"] >= 0 else "down"), unsafe_allow_html=True)
        done = view[view["status"].isin(["WIN", "LOSS"])].sort_values("id")
        d1, d2, d3 = st.columns([1, 2, 2])
        with d1:
            w = int((done["status"] == "WIN").sum())
            plot(style(go.Figure(go.Pie(labels=["Vinti", "Persi"], values=[w, len(done) - w], hole=.68,
                                        marker=dict(colors=["#00e0b8", "#ff5c8a"]), textinfo="label+percent")), 260).update_layout(showlegend=False), "j_pie")
        with d2:
            y = done["pnl"].cumsum()
            plot(style(go.Figure(go.Scatter(x=list(range(1, len(y) + 1)), y=y, fill="tozeroy", line=dict(color="#7c5cff", width=3),
                                            fillcolor="rgba(124,92,255,.15)")), 260), "j_eq")
        with d3:
            by = done.groupby("ticker")["pnl"].sum().sort_values()
            plot(style(go.Figure(go.Bar(x=by.values, y=by.index, orientation="h",
                                        marker_color=["#00e0b8" if v >= 0 else "#ff5c8a" for v in by.values])), 260), "j_bar")
        ai_only = trades_all[(trades_all["source"] == "AI") & trades_all["status"].isin(["WIN", "LOSS"])]
        if not ai_only.empty:
            st.markdown("#### 🏆 Scorecard degli agenti")
            st.caption("Quali analisti erano d'accordo nei trade vincenti? Togli peso a chi sbaglia.")
            table(core.agent_scorecard(ai_only))
    if not view.empty:
        st.markdown("#### 🗂️ Storico")
        hist = view[["id", "ts", "ticker", "interval", "direction", "source", "entry", "stop", "tp", "rr", "status", "r_multiple", "pnl"]].copy()
        hist["ts"] = hist["ts"].str[:16].str.replace("T", " ")
        table(hist.round(4))

    agent_card("journal")
    if st.button("🕰️ Chiedi a Cronos di analizzare il journal"):
        if not api_key:
            st.error("Inserisci la API key in ⚙️ Impostazioni.")
        else:
            try:
                with st.spinner("Cronos sta studiando i tuoi trade…"):
                    st.markdown(core.call_chat(api_key, model_smart, core.AGENTS["journal"]["system"],
                                               [{"role": "user", "content": journal_context(trades_all)}], prov))
            except Exception as e:
                st.error(f"Errore: {e}")

# ------------------------------------------------------------ 6. STRUMENTI
with t_tools:
    ta, tb, tc = st.tabs(["📐 Size della posizione", "⚖️ Pareggio e R:R", "🎲 Simulatore di rischio"])
    with ta:
        x1, x2, x3, x4 = st.columns(4)
        cap = x1.number_input("Capitale (€)", min_value=1.0, value=float(capital), key="ps_cap")
        rp = x2.number_input("Rischio (%)", min_value=0.1, max_value=10.0, value=float(risk_pct), key="ps_risk")
        en = x3.number_input("Entry", min_value=0.0, value=100.0, format="%.5f", key="ps_en")
        sl = x4.number_input("Stop loss", min_value=0.0, value=98.0, format="%.5f", key="ps_sl")
        if en > 0 and sl > 0 and en != sl:
            risk_eur, size = cap * rp / 100, cap * rp / 100 / abs(en - sl)
            r = st.columns(3)
            r[0].markdown(kpi("Rischio massimo", f"{risk_eur:,.2f} €"), unsafe_allow_html=True)
            r[1].markdown(kpi("Size (unità)", f"{size:,.4g}"), unsafe_allow_html=True)
            r[2].markdown(kpi("Valore posizione", f"{size * en:,.0f} €", f"{size * en / cap * 100:.0f}% del capitale"), unsafe_allow_html=True)
        else:
            st.info("Inserisci entry e stop diversi tra loro.")
    with tb:
        rr_in = st.slider("R:R del tuo setup", 0.5, 5.0, 2.0, 0.1)
        need = 1 / (1 + rr_in) * 100
        mine = st.slider("Il tuo winrate stimato (%)", 10, 90, 45)
        exp_r = mine / 100 * rr_in - (1 - mine / 100)
        r = st.columns(2)
        r[0].markdown(kpi("Winrate di pareggio", f"{need:.1f}%", "sotto questa soglia perdi"), unsafe_allow_html=True)
        r[1].markdown(kpi("Expectancy", f"{exp_r:+.2f} R", "per ogni trade", "up" if exp_r >= 0 else "down"), unsafe_allow_html=True)
        xs = np.arange(10, 91)
        fig = go.Figure(go.Scatter(x=xs, y=xs / 100 * rr_in - (1 - xs / 100), line=dict(color="#7c5cff", width=3),
                                   hovertemplate="Winrate %{x}%<br>Expectancy %{y:.2f} R<extra></extra>"))
        fig.add_hline(y=0, line_dash="dash", line_color="#ff5c8a")
        fig.add_vline(x=mine, line_dash="dot", line_color="#00e0b8")
        fig.update_layout(xaxis_title="Winrate %", yaxis_title="Expectancy (R)")
        plot(style(fig, 280), "t_be")
    with tc:
        m1, m2, m3, m4 = st.columns(4)
        sw = m1.slider("Winrate (%)", 20, 80, 45, key="sim_w")
        sr = m2.slider("R:R", 0.5, 4.0, 2.0, 0.1, key="sim_r")
        sk = m3.slider("Rischio per trade (%)", 0.25, 5.0, 1.0, 0.25, key="sim_k")
        sn = m4.slider("Numero di trade", 20, 300, 100, 10, key="sim_n")
        eq, res_mc = core.monte_carlo(sw / 100, sr, sk, sn)
        r = st.columns(4)
        r[0].markdown(kpi("Capitale finale (mediana)", f"{res_mc['median_final'] * 100:.0f}%", "di quello iniziale"), unsafe_allow_html=True)
        r[1].markdown(kpi("Probabilità di perdita", f"{res_mc['p_loss'] * 100:.0f}%"), unsafe_allow_html=True)
        r[2].markdown(kpi("Drawdown mediano", f"{res_mc['median_dd'] * 100:.0f}%"), unsafe_allow_html=True)
        r[3].markdown(kpi("Prob. drawdown > 20%", f"{res_mc['p_dd20'] * 100:.0f}%"), unsafe_allow_html=True)
        fig = go.Figure()
        for path in eq[:60]:
            fig.add_trace(go.Scatter(y=path * 100, mode="lines", line=dict(width=1, color="rgba(124,92,255,.22)"), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(y=np.median(eq, axis=0) * 100, mode="lines", line=dict(width=4, color="#00e0b8"), name="Mediana"))
        fig.update_layout(xaxis_title="Trade", yaxis_title="Capitale (%)")
        plot(style(fig, 360), "t_mc")
        st.caption("Simulazione teorica: la realtà ha slippage, commissioni e serie di perdite più dure. Serve a capire quanto rischiare, non a prevedere.")

# ------------------------------------------------------------ 7. TEAM
with t_team:
    st.markdown("#### 🔄 Come lavora il desk")
    st.markdown('<div class="flow"><div class="step">🔭 Orione · 🧭 Atlante · 📰 Eco</div>→<div class="step">😈 Nemesi</div>→'
                '<div class="step">🛡️ Aegis</div>→<div class="step">🎯 Apex</div>→<div class="step">🧮 Piano di trade (Python)</div></div>',
                unsafe_allow_html=True)
    st.markdown("#### 👥 Il tuo team")
    keys = list(core.AGENTS)
    for row in range(0, len(keys), 3):
        for col, key in zip(st.columns(3), keys[row:row + 3]):
            a = core.AGENTS[key]
            col.markdown(f'<div class="card"><div class="agent"><div class="avatar">{a["icon"]}</div><div><b style="font-size:1.1rem">{a["name"]}</b>'
                         f'<br><span class="mute">{a["role"]}</span></div></div><div style="margin-top:10px">{AGENT_DESC[key]}</div></div>',
                         unsafe_allow_html=True)
