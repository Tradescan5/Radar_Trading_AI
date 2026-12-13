
App
 · PY
import streamlit as st
import plotly.graph_objects as go
 
import core
 
st.set_page_config(page_title="Trading Agents Desk", page_icon="📈", layout="wide")
st.title("📈 Trading Agents Desk")
st.caption("Un team di agenti Claude con ruoli distinti. Paper trading + journal per misurare il winrate reale.")
 
# ------------------------------------------------------------ SIDEBAR
def _secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default
 
with st.sidebar:
    st.header("⚙️ Impostazioni")
    api_key = st.text_input("Anthropic API key", value=_secret("ANTHROPIC_API_KEY"), type="password")
    model_fast = st.text_input("Modello analisti (economico)", value=_secret("MODEL_FAST", "claude-haiku-5-5"))
    model_smart = st.text_input("Modello decisori (più forte)", value=_secret("MODEL_SMART", "claude-sonnet-5-5"),
                                help="Usato da Avvocato del Diavolo, Risk Manager e Head Trader.")
    st.divider()
    capital = st.number_input("Capitale (€)", min_value=100.0, value=10000.0, step=500.0)
    risk_pct = st.slider("Rischio per trade (%)", 0.1, 3.0, 1.0, 0.1)
    min_conf = st.slider("Confidenza minima per operare (%)", 40, 95, 65, 5)
    min_rr = st.slider("R:R minimo", 1.0, 3.0, 1.5, 0.1)
    st.divider()
    st.warning("Non è consulenza finanziaria. Valida la strategia in paper trading prima di usare soldi veri.")
 
 
def chart(result, plan=None):
    d = core.add_indicators(result["df"]).tail(120)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"], close=d["Close"], name="Prezzo"))
    for n, col in ((20, "#f59e0b"), (50, "#3b82f6"), (200, "#8b5cf6")):
        fig.add_trace(go.Scatter(x=d.index, y=d[f"EMA{n}"], name=f"EMA{n}", line=dict(width=1, color=col)))
    if plan and plan.get("trade"):
        for label, y, color in (("Entry", plan["entry"], "#94a3b8"), ("Stop", plan["stop"], "#ef4444"), ("TP", plan["tp"], "#22c55e")):
            fig.add_hline(y=y, line_dash="dash", line_color=color, annotation_text=label)
    fig.update_layout(height=480, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=10, b=0))
    return fig
 
 
tab1, tab2, tab3 = st.tabs(["🧠 Analisi", "📒 Journal & Winrate", "ℹ️ Come funziona"])
 
# ------------------------------------------------------------ ANALISI
with tab1:
    c1, c2, c3 = st.columns([2, 1, 1])
    ticker = c1.text_input("Simbolo", "BTC-USD", help="Formato Yahoo Finance: BTC-USD, EURUSD=X, AAPL, ^GSPC, GC=F")
    interval = c2.selectbox("Timeframe", ["5m", "15m", "30m", "1h", "1d"], index=3)
    run = c3.button("🚀 Avvia il desk", type="primary", use_container_width=True)
 
    if run:
        if not api_key:
            st.error("Inserisci la API key di Anthropic nella sidebar.")
        else:
            try:
                with st.status("Il desk sta lavorando…", expanded=True) as status:
                    res = core.run_pipeline(api_key, model_fast, model_smart, ticker.strip(), interval, on_step=st.write)
                    status.update(label="Analisi completata", state="complete")
                res["plan"] = core.build_plan(res, capital, risk_pct, min_conf, min_rr)
                st.session_state["result"] = res
            except Exception as e:
                st.error(f"Errore: {e}")
 
    res = st.session_state.get("result")
    if res:
        plan = res["plan"]
        head = res["agents"]["head"]
        if plan.get("trade"):
            st.success(f"**{plan['direction']}** su {res['ticker']} — confidenza {plan['confidence']:.0f}%")
            m = st.columns(5)
            m[0].metric("Entry", f"{plan['entry']:.5g}")
            m[1].metric("Stop", f"{plan['stop']:.5g}")
            m[2].metric("Take profit", f"{plan['tp']:.5g}")
            m[3].metric("R:R", f"{plan['rr']:.1f}")
            m[4].metric("Size (unità)", f"{plan['size']:.4g}", help=f"Rischio: {plan['risk_amount']:.2f} €")
            st.write(plan["rationale"])
            if st.button("📝 Registra nel journal (paper trade)"):
                core.save_trade(res, plan)
                st.toast("Trade registrato ✅")
        else:
            st.info(f"**NO TRADE** — {plan.get('reason')}")
            if head.get("rationale"):
                st.write(head["rationale"])
 
        st.plotly_chart(chart(res, plan))
 
        st.subheader("Il lavoro degli agenti")
        for key in ("technical", "higher_tf", "sentiment", "devil", "risk", "head"):
            a, data = core.AGENTS[key], res["agents"][key]
            badge = data.get("bias") or data.get("decision") or ("approvato" if data.get("approve") else "")
            with st.expander(f"{a['icon']} {a['name']}  —  {badge}"):
                st.json(data)
 
# ------------------------------------------------------------ JOURNAL
with tab2:
    if st.button("🔄 Aggiorna trade aperti"):
        n = core.update_open_trades()
        st.toast(f"{n} trade chiusi")
    trades = core.load_trades()
    s = core.stats(trades)
    if s["n"] == 0:
        st.info("Ancora nessun trade chiuso. Registra paper trade dalla tab Analisi e poi aggiorna qui.")
    else:
        k = st.columns(4)
        k[0].metric("Winrate", f"{s['winrate']:.1f}%")
        k[1].metric("Trade chiusi", s["n"])
        k[2].metric("R medio (expectancy)", f"{s['avg_r']:.2f}")
        k[3].metric("P&L", f"{s['pnl']:.2f} €")
        done = trades[trades["status"].isin(["WIN", "LOSS"])].sort_values("id")
        st.line_chart(done.set_index("id")["pnl"].cumsum(), height=220)
        st.subheader("Scorecard degli agenti")
        st.caption("Quali analisti hanno davvero contribuito ai trade vincenti? Serve per togliere peso a chi sbaglia.")
        st.dataframe(core.agent_scorecard(trades), hide_index=True)
    if not trades.empty:
        st.subheader("Storico")
        st.dataframe(trades.drop(columns=["agent_biases", "rationale"]), hide_index=True)
 
# ------------------------------------------------------------ INFO
with tab3:
    st.markdown("""
**Flusso del desk**
1. **Analista Tecnico**, **Stratega Multi-Timeframe**, **Analista Sentiment & News** lavorano in parallelo.
2. L'**Avvocato del Diavolo** attacca il loro consenso e può ridurre la confidenza.
3. Il **Risk Manager** può porre il veto e propone stop (in ATR) e R:R.
4. L'**Head Trader** decide LONG / SHORT / NO TRADE.
5. **Entry, stop, target e dimensione sono calcolati da codice Python**, non dall'LLM, con i tuoi parametri di rischio.
6. I trade finiscono nel **journal**: lo script controlla se è stato toccato prima TP o SL (se nella stessa candela, conta lo SL).
 
**Come migliorare davvero il winrate:** non con un prompt migliore, ma misurando. Guarda la scorecard,
alza la confidenza minima, elimina i setup che perdono e accumula almeno 50–100 trade prima di trarre conclusioni.
Nota: su Streamlit Cloud il file `journal.db` si azzera ai riavvii; per uno storico permanente usa Supabase o Google Sheets.
""")
