import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import core

st.set_page_config(page_title="RADAR · Trading Desk", page_icon="📡", layout="wide")

st.markdown("""<style>
.stApp{background:radial-gradient(1100px 600px at 8% -10%,#1d2160 0%,transparent 60%),
 radial-gradient(900px 500px at 100% 0%,#0d4252 0%,transparent 55%),#0b1020}
.hero{padding:26px 30px;border-radius:22px;margin-bottom:18px;border:1px solid rgba(255,255,255,.09);
 background:linear-gradient(120deg,rgba(139,92,246,.28),rgba(34,211,166,.14))}
.hero h1{margin:0;font-size:2.2rem;letter-spacing:.5px}.hero p{margin:6px 0 0;opacity:.78}
.card{padding:14px 18px;border-radius:16px;margin:8px 0 12px;background:rgba(255,255,255,.045);
 border:1px solid rgba(255,255,255,.09)}
.agent{display:flex;gap:12px;align-items:center}
.avatar{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;font-size:22px;
 background:linear-gradient(135deg,#8b5cf6,#22d3a6)}
.pill{display:inline-block;padding:2px 11px;border-radius:999px;font-size:.78rem;font-weight:700}
.long{background:rgba(34,197,94,.2);color:#4ade80}.short{background:rgba(239,68,68,.2);color:#f87171}
.neutral{background:rgba(148,163,184,.18);color:#cbd5e1}
div[data-testid="stMetric"]{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09);
 padding:12px 16px;border-radius:14px}
.stTabs [data-baseweb="tab-list"]{gap:8px}
.stTabs [data-baseweb="tab"]{padding:10px 20px;border-radius:12px;background:rgba(255,255,255,.045)}
.stTabs [aria-selected="true"]{background:linear-gradient(120deg,rgba(139,92,246,.5),rgba(34,211,166,.32))}
</style>""", unsafe_allow_html=True)


def _secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


# ------------------------------------------------------------ SIDEBAR
with st.sidebar:
    st.header("⚙️ Impostazioni")
    provider = st.radio("Provider IA", ["Gemini (gratis, con limiti)", "Claude (a pagamento)"])
    is_gemini = provider.startswith("Gemini")
    if is_gemini:
        api_key = st.text_input("Gemini API key", value=_secret("GEMINI_API_KEY"), type="password")
        d_fast = d_smart = _secret("GEMINI_MODEL", "gemini-flash-lite-latest")
    else:
        api_key = st.text_input("Anthropic API key", value=_secret("ANTHROPIC_API_KEY"), type="password")
        d_fast, d_smart = _secret("MODEL_FAST", "claude-haiku-5-5"), _secret("MODEL_SMART", "claude-sonnet-5-5")
    model_fast = st.text_input("Modello analisti", value=d_fast, key=f"fast_{is_gemini}",
                               help="Con Gemini usa il nome esatto del modello che vedi in Google AI Studio.")
    model_smart = st.text_input("Modello decisori e chat", value=d_smart, key=f"smart_{is_gemini}")
    st.divider()
    capital = st.number_input("Capitale (€)", min_value=100.0, value=10000.0, step=500.0)
    risk_pct = st.slider("Rischio per trade (%)", 0.1, 3.0, 1.0, 0.1)
    min_conf = st.slider("Confidenza minima per operare (%)", 40, 95, 65, 5)
    min_rr = st.slider("R:R minimo", 1.0, 3.0, 1.5, 0.1)
    st.divider()
    st.warning("Non è consulenza finanziaria. Valida tutto in paper trading prima di usare soldi veri.")

prov = "gemini" if is_gemini else "claude"

chips = "".join(f'<span class="pill neutral" style="margin:3px 4px 0 0">{a["icon"]} {a["name"]}</span>'
                for a in core.AGENTS.values())
st.markdown(f'<div class="hero"><h1>📡 RADAR <span style="opacity:.55;font-weight:400">· Trading Desk</span></h1>'
            f'<p>{len(core.AGENTS)} agenti IA al lavoro per te: segnali, revisione dei tuoi trade, chat privata e journal.</p>'
            f'<div style="margin-top:12px">{chips}</div></div>', unsafe_allow_html=True)


# ------------------------------------------------------------ HELPER
def pill(text):
    cls = {"long": "long", "short": "short"}.get(str(text).lower(), "neutral")
    return f'<span class="pill {cls}">{str(text).upper()}</span>'


def agent_card(key):
    a = core.AGENTS[key]
    st.markdown(f'<div class="card agent"><div class="avatar">{a["icon"]}</div>'
                f'<div><b>{a["name"]}</b> <span style="opacity:.65">· {a["role"]}</span></div></div>',
                unsafe_allow_html=True)


def bullets(x):
    x = [x] if isinstance(x, str) else (x or [])
    return "\n".join(f"- {i}" for i in x) or "- n/d"


def run_desk(sym, interval, log):
    res = core.run_pipeline(api_key, model_fast, model_smart, sym, interval, on_step=log, provider=prov)
    res["plan"] = core.build_plan(res, capital, risk_pct, min_conf, min_rr)
    return res


def chart(res, plan=None):
    d = core.add_indicators(res["df"]).tail(120)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"], name="Prezzo"))
    for n, col in ((20, "#f59e0b"), (50, "#3b82f6"), (200, "#a78bfa")):
        fig.add_trace(go.Scatter(x=d.index, y=d[f"EMA{n}"], name=f"EMA{n}", line=dict(width=1, color=col)))
    if plan and plan.get("trade"):
        for label, y, color in (("Entry", plan["entry"], "#94a3b8"), ("Stop", plan["stop"], "#ef4444"), ("TP", plan["tp"], "#22c55e")):
            fig.add_hline(y=y, line_dash="dash", line_color=color, annotation_text=label)
    fig.update_layout(height=460, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=10, b=0),
                      template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def show_result(res, k):
    plan, head = res["plan"], res["agents"]["head"]
    if plan.get("trade"):
        st.markdown(f'{pill(plan["direction"])} &nbsp; <b>{res["ticker"]}</b> · confidenza {plan["confidence"]:.0f}%',
                    unsafe_allow_html=True)
        m = st.columns(5)
        m[0].metric("Entry", f"{plan['entry']:.5g}")
        m[1].metric("Stop", f"{plan['stop']:.5g}")
        m[2].metric("Take profit", f"{plan['tp']:.5g}")
        m[3].metric("R:R", f"{plan['rr']:.1f}")
        m[4].metric("Size (unità)", f"{plan['size']:.4g}", help=f"Rischio: {plan['risk_amount']:.2f} €")
        st.write(plan["rationale"])
        if st.button("📝 Registra nel journal (paper trade)", key=f"save_{k}"):
            core.save_trade(res, plan)
            st.toast("Trade registrato ✅")
    else:
        st.markdown(f'{pill("no trade")} &nbsp; <b>{res["ticker"]}</b>', unsafe_allow_html=True)
        st.info(plan.get("reason"))
        if head.get("rationale"):
            st.write(head["rationale"])
    st.plotly_chart(chart(res, plan), key=f"chart_{k}")
    for key in ("technical", "higher_tf", "sentiment", "devil", "risk", "head"):
        a, data = core.AGENTS[key], res["agents"][key]
        badge = data.get("bias") or data.get("decision") or ("approvato" if data.get("approve") else "")
        with st.expander(f"{a['icon']} {a['name']} · {a['role']}  —  {badge}"):
            st.json(data)


def journal_context(df):
    if df.empty:
        return "Il journal è ancora vuoto."
    cols = ["ticker", "direction", "source", "rr", "confidence", "status", "r_multiple"]
    return json.dumps({"stats": core.stats(df), "ultimi_trade": df.head(25)[cols].to_dict("records")},
                      default=str, ensure_ascii=False)


tab_radar, tab_mine, tab_chat, tab_journal = st.tabs(
    ["📡 Radar AI", "🧾 I miei trade", "🔮 Chat privata", "📒 Journal"])

# ------------------------------------------------------------ 1. RADAR AI
with tab_radar:
    c1, c2 = st.columns([1, 3])
    interval = c1.selectbox("Timeframe", ["5m", "15m", "30m", "1h", "1d"], index=3)
    mode = c2.radio("Modalità", ["Singolo asset", "Scanner watchlist"], horizontal=True)

    if mode == "Singolo asset":
        ticker = st.text_input("Simbolo", "BTC-USD", help="Formato Yahoo Finance: BTC-USD, EURUSD=X, AAPL, ^GSPC, GC=F")
        if st.button("🚀 Avvia il desk", type="primary"):
            if not api_key:
                st.error("Inserisci la API key nella sidebar.")
            else:
                try:
                    with st.status("Il team sta lavorando…", expanded=True) as status:
                        res = run_desk(ticker.strip(), interval, st.write)
                        status.update(label="Analisi completata", state="complete")
                    st.session_state["results"] = [res]
                except Exception as e:
                    st.error(f"Errore: {e}")
    else:
        wl = st.text_input("Watchlist (separata da virgole)", "BTC-USD, ETH-USD, EURUSD=X, GC=F, AAPL")
        st.caption("Il pre-scan usa solo indicatori (gratis, niente IA). Gli agenti analizzano solo gli asset che scegli.")
        if st.button("🔍 Pre-scan gratuito"):
            rows = []
            for s in [x.strip() for x in wl.split(",") if x.strip()][:15]:
                try:
                    rows.append(core.quick_screen(s, interval))
                except Exception:
                    rows.append({"ticker": s, "price": None, "rsi": None, "flags": ["dati non disponibili"]})
            st.session_state["screen"] = rows
        rows = st.session_state.get("screen")
        if rows:
            st.dataframe(pd.DataFrame([{**r, "flags": ", ".join(r["flags"]) or "—"} for r in rows]), hide_index=True)
            cands = [r["ticker"] for r in rows if r["flags"] and r["flags"] != ["dati non disponibili"]]
            pick = st.multiselect("Da far analizzare agli agenti (6 chiamate IA ciascuno)",
                                  [r["ticker"] for r in rows], default=cands[:3])
            if st.button("🚀 Analizza i selezionati", type="primary") and pick:
                if not api_key:
                    st.error("Inserisci la API key nella sidebar.")
                else:
                    results = []
                    with st.status("Il team sta lavorando…", expanded=True) as status:
                        for s in pick:
                            st.write(f"**{s}**")
                            try:
                                results.append(run_desk(s, interval, st.write))
                            except Exception as e:
                                st.write(f"❌ {s}: {e}")
                        status.update(label="Scansione completata", state="complete")
                    st.session_state["results"] = results

    results = st.session_state.get("results", [])
    for i, res in enumerate(results):
        with st.expander(f"{res['ticker']} · {res['interval']} — {res['plan'].get('direction', 'NO TRADE')}",
                         expanded=len(results) == 1):
            show_result(res, i)

# ------------------------------------------------------------ 2. I MIEI TRADE
with tab_mine:
    agent_card("mentor")
    st.write("Inserisci un trade tuo: Mentore lo confronta con il mercato attuale e te lo valuta senza sconti.")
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
            st.error("Inserisci la API key nella sidebar.")
        elif not ok:
            st.error("Controlla i livelli: per un LONG serve stop < entry < take profit (al contrario per uno SHORT).")
        else:
            t = {"ticker": p_ticker.strip(), "interval": p_int, "direction": p_dir, "entry": p_entry, "stop": p_stop,
                 "tp": p_tp, "rr": round(abs(p_tp - p_entry) / abs(p_entry - p_stop), 2), "risk_amount": p_risk,
                 "notes": p_notes}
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

# ------------------------------------------------------------ 3. CHAT PRIVATA
with tab_chat:
    agent_card("chat")
    st.caption("Conversazione privata: resta solo in questa sessione e non viene salvata. Sibilla conosce il tuo journal.")
    st.session_state.setdefault("chat", [])
    if st.button("🗑️ Nuova conversazione"):
        st.session_state["chat"] = []
        st.rerun()
    for m in st.session_state["chat"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    q = st.chat_input("Scrivi a Sibilla…")
    if q:
        if not api_key:
            st.error("Inserisci la API key nella sidebar.")
        else:
            st.session_state["chat"].append({"role": "user", "content": q})
            with st.chat_message("user"):
                st.markdown(q)
            with st.chat_message("assistant"):
                try:
                    hist = st.session_state["chat"][-20:]
                    if hist[0]["role"] != "user":
                        hist = hist[1:]
                    system = core.AGENTS["chat"]["system"] + "\n\nJournal dell'utente:\n" + journal_context(core.load_trades())
                    with st.spinner("Sibilla sta pensando…"):
                        ans = core.call_chat(api_key, model_smart, system, hist, prov)
                except Exception as e:
                    ans = f"Errore: {e}"
                st.markdown(ans)
            st.session_state["chat"].append({"role": "assistant", "content": ans})

# ------------------------------------------------------------ 4. JOURNAL
with tab_journal:
    j1, j2 = st.columns([1, 3])
    if j1.button("🔄 Aggiorna trade aperti"):
        st.toast(f"{core.update_open_trades()} trade chiusi")
    src = j2.radio("Mostra", ["Tutti", "AI", "Personali"], horizontal=True)
    trades = core.load_trades()
    view = trades if src == "Tutti" else trades[trades["source"] == ("AI" if src == "AI" else "PERSONAL")]
    s = core.stats(view)
    if s["n"] == 0:
        st.info("Ancora nessun trade chiuso. Registra trade dal Radar o dai tuoi trade, poi aggiorna qui.")
    else:
        k = st.columns(4)
        k[0].metric("Winrate", f"{s['winrate']:.1f}%")
        k[1].metric("Trade chiusi", s["n"])
        k[2].metric("R medio", f"{s['avg_r']:.2f}")
        k[3].metric("P&L", f"{s['pnl']:.2f} €")
        done = view[view["status"].isin(["WIN", "LOSS"])].sort_values("id")
        st.line_chart(done.set_index("id")["pnl"].cumsum(), height=220)
        ai_only = trades[trades["source"] == "AI"]
        if not ai_only[ai_only["status"].isin(["WIN", "LOSS"])].empty:
            st.subheader("Scorecard degli agenti")
            st.caption("Quali analisti erano d'accordo nei trade vincenti? Togli peso a chi sbaglia.")
            st.dataframe(core.agent_scorecard(ai_only), hide_index=True)
    if not view.empty:
        st.subheader("Storico")
        st.dataframe(view.drop(columns=["agent_biases", "rationale", "analysis"]), hide_index=True)

    agent_card("journal")
    if st.button("🕰️ Chiedi a Cronos di analizzare il journal"):
        if not api_key:
            st.error("Inserisci la API key nella sidebar.")
        else:
            try:
                with st.spinner("Cronos sta studiando i tuoi trade…"):
                    st.markdown(core.call_chat(api_key, model_smart, core.AGENTS["journal"]["system"],
                                               [{"role": "user", "content": journal_context(trades)}], prov))
            except Exception as e:
                st.error(f"Errore: {e}")
