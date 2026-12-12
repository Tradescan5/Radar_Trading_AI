import pandas as pd
import streamlit as st
from google import genai

st.set_page_config(
    page_title="Radar Trading AI — Interactive Desk",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODEL_NAME = "gemini-3.5-flash-lite"

# --- SFONDO E STILE GRAFICO ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #070B14;
        background-image:
            radial-gradient(circle at 12% 10%, rgba(16, 185, 129, 0.14), transparent 38%),
            radial-gradient(circle at 88% 18%, rgba(56, 189, 248, 0.13), transparent 40%),
            radial-gradient(circle at 50% 95%, rgba(139, 92, 246, 0.10), transparent 45%);
        background-attachment: fixed;
    }
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
    }
    .hero-banner {
        background: linear-gradient(125deg, rgba(17, 24, 39, 0.88) 0%, rgba(30, 41, 59, 0.78) 100%);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 18px;
        padding: 1.35rem 1.6rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
    }
    .hero-badge {
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #34D399;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 3px 10px;
        border-radius: 999px;
        margin-bottom: 0.55rem;
    }
    .hero-title {
        font-size: 1.8rem;
        font-weight: 750;
        color: #F8FAFC;
        margin: 0;
        line-height: 1.2;
    }
    .hero-sub {
        font-size: 0.94rem;
        color: #94A3B8;
        margin-top: 0.35rem;
    }
    div[data-testid="stMetric"] {
        background: rgba(17, 24, 39, 0.78);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 0.9rem 1.1rem;
    }
    .trade-card {
        background: rgba(15, 23, 42, 0.82);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-left-width: 4px;
        border-radius: 14px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.9rem;
    }
    .card-ok { border-left-color: #10B981; }
    .card-no { border-left-color: #EF4444; }
    .card-warn { border-left-color: #F59E0B; }
    .card-wait { border-left-color: #38BDF8; }
    </style>
    """,
    unsafe_allow_html=True,
)


def calcola_rr(row) -> float:
    try:
        entry = float(row.get("Ingresso"))
        sl = float(row.get("Stop Loss"))
        tp = float(row.get("Take Profit"))
        rischio = abs(entry - sl)
        rendimento = abs(tp - entry)
        if rischio <= 0 or rendimento <= 0:
            return 0.0
        return round(rendimento / rischio, 2)
    except (TypeError, ValueError):
        return 0.0


def aggiorna_colonna_rr(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["R:R"] = out.apply(calcola_rr, axis=1)
    return out


def get_gemini_client():
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def chiedi_gemini(prompt: str) -> str:
    client = get_gemini_client()
    if client is None:
        return "⚠️ Imposta `GEMINI_API_KEY` nei Secrets di Streamlit Cloud per attivare l'AI."
    try:
        res = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return (res.text or "").strip()
    except Exception as e:
        return f"Errore AI: {e}"


if "posizioni_df" not in st.session_state:
    base_df = pd.DataFrame(
        [
            {
                "Asset": "XAU/USD",
                "Direzione": "LONG",
                "TF": "M15",
                "Ingresso": 2650.0,
                "Stop Loss": 2642.0,
                "Take Profit": 2670.0,
                "R:R": 2.5,
                "Note": "Breakout massimo intraday",
                "Verdetto": "Da analizzare",
                "Analisi Agenti": "",
            },
            {
                "Asset": "GBP/CHF",
                "Direzione": "SHORT",
                "TF": "H1",
                "Ingresso": 1.1240,
                "Stop Loss": 1.1275,
                "Take Profit": 1.1160,
                "R:R": 2.29,
                "Note": "Divergenza RSI su resistenza",
                "Verdetto": "Da analizzare",
                "Analisi Agenti": "",
            },
        ]
    )
    st.session_state.posizioni_df = aggiorna_colonna_rr(base_df)

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = [
        {
            "role": "assistant",
            "content": "Ciao! Scrivi pure qui le tue domande: leggo in tempo reale la tabella a sinistra e ti aiuto su setup, rischio e livelli.",
        }
    ]

st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">● Live Interactive Desk</div>
        <div class="hero-title">📡 Radar Trading AI</div>
        <div class="hero-sub">Tabella stile Excel • Valutazione Agenti • Assistente AI con chat in tempo reale</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("🎛️ Opzioni")
    mostra_grafico = st.toggle("Mostra grafico R:R", value=True)
    mostra_schede = st.toggle("Mostra schede agenti", value=True)

    st.divider()
    uploaded = st.file_uploader("📂 Carica CSV", type=["csv"])
    if uploaded is not None:
        st.session_state.posizioni_df = aggiorna_colonna_rr(pd.read_csv(uploaded))
        st.success("CSV caricato!")

    st.download_button(
        "⬇️ Scarica CSV",
        data=st.session_state.posizioni_df.to_csv(index=False).encode("utf-8"),
        file_name="posizioni_trading.csv",
        mime="text/csv",
        use_container_width=True,
    )

    if st.button("🧹 Pulisci chat", use_container_width=True):
        st.session_state.chat_messages = [st.session_state.chat_messages[0]]
        st.rerun()

df_kpi = st.session_state.posizioni_df
tot_pos = len(df_kpi)
n_ok = int(df_kpi["Verdetto"].astype(str).str.contains("APPROVATO", case=False, na=False).sum())
n_no = int(df_kpi["Verdetto"].astype(str).str.contains("SCARTATO", case=False, na=False).sum())
rr_validi = df_kpi[df_kpi["R:R"] > 0]["R:R"]
rr_medio = f"{rr_validi.mean():.2f}" if len(rr_validi) > 0 else "0.00"

k1, k2, k3, k4 = st.columns(4)
k1.metric("📊 Posizioni", tot_pos)
k2.metric("✅ Approvate", n_ok)
k3.metric("⛔ Scartate", n_no)
k4.metric("⚖️ R:R Medio", rr_medio)

st.write("")

col_left, col_right = st.columns([1.45, 1.0], gap="large")

with col_left:
    st.subheader("📑 Tabella Posizioni (stile Excel)")
    st.caption("Fai clic su qualsiasi cella per modificarla o clicca su `+` in basso per aggiungere nuove righe.")

    edited = st.data_editor(
        st.session_state.posizioni_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Asset": st.column_config.TextColumn("Asset", required=True),
            "Direzione": st.column_config.SelectboxColumn("Direzione", options=["LONG", "SHORT"], required=True),
            "TF": st.column_config.SelectboxColumn("TF", options=["M1", "M5", "M15", "M30", "H1", "H4", "D1"]),
            "Ingresso": st.column_config.NumberColumn("Ingresso", format="%.5f"),
            "Stop Loss": st.column_config.NumberColumn("Stop Loss", format="%.5f"),
            "Take Profit": st.column_config.NumberColumn("Take Profit", format="%.5f"),
            "R:R": st.column_config.NumberColumn("R:R", format="%.2f", disabled=True),
            "Note": st.column_config.TextColumn("Note"),
            "Verdetto": st.column_config.TextColumn("Verdetto", disabled=True),
            "Analisi Agenti": st.column_config.TextColumn("Analisi Agenti", disabled=True),
        },
    )
    st.session_state.posizioni_df = aggiorna_colonna_rr(edited)

    act1, act2 = st.columns(2)
    with act1:
        run_new = st.button("🤖 Analizza nuove posizioni", type="primary", use_container_width=True)
    with act2:
        run_all = st.button("🔁 Rianalizza tutte", use_container_width=True)

    if run_new or run_all:
        df_proc = st.session_state.posizioni_df.copy()
        count = 0
        with st.spinner("Gli agenti stanno analizzando le posizioni..."):
            for i, r in df_proc.iterrows():
                asset = str(r.get("Asset") or "").strip()
                if not asset:
                    continue
                verd = str(r.get("Verdetto") or "").strip()
                if not run_all and verd not in ["", "Da analizzare", "None", "nan"]:
                    continue

                info_trade = (
                    f"Asset: {asset} | Direzione: {r.get('Direzione')} | TF: {r.get('TF')} | "
                    f"Ingresso: {r.get('Ingresso')} | SL: {r.get('Stop Loss')} | TP: {r.get('Take Profit')} | "
                    f"R:R: {r.get('R:R')} | Note: {r.get('Note')}"
                )
                rep_ana = chiedi_gemini(
                    "Sei un Analista Tecnico. Rispondi in italiano (max 4 righe) valutando setup, "
                    f"direzione e livelli:\n{info_trade}"
                )
                rep_risk = chiedi_gemini(
                    "Sei un Risk Manager. Valuta l'R:R e inizia OBBLIGATORIAMENTE con "
                    "'APPROVATO - ' oppure 'SCARTATO - ' seguito da una motivazione sintetica (max 3 righe).\n"
                    f"Trade: {info_trade}\nAnalista: {rep_ana}"
                )

                upper_r = rep_risk.upper()
                if "APPROVATO" in upper_r:
                    df_proc.at[i, "Verdetto"] = "✅ APPROVATO"
                elif "SCARTATO" in upper_r:
                    df_proc.at[i, "Verdetto"] = "⛔ SCARTATO"
                else:
                    df_proc.at[i, "Verdetto"] = "⚠️ DA RIVEDERE"

                df_proc.at[i, "Analisi Agenti"] = f"**Analista:** {rep_ana}\n\n**Risk Manager:** {rep_risk}"
                count += 1

        st.session_state.posizioni_df = df_proc
        if count > 0:
            st.toast(f"Analizzate {count} posizioni!", icon="✅")
            st.rerun()
        else:
            st.info("Nessuna nuova riga da analizzare.")

    if mostra_grafico and len(st.session_state.posizioni_df) > 0:
        st.write("")
        st.subheader("📈 Rischio / Rendimento (R:R)")
        chart_df = st.session_state.posizioni_df.copy()
        chart_df["Etichetta"] = chart_df["Asset"].astype(str) + " #" + (chart_df.index + 1).astype(str)
        st.bar_chart(chart_df.set_index("Etichetta")["R:R"], height=210)

    if mostra_schede:
        st.write("")
        st.subheader("🧠 Report Agenti")
        for _, r in st.session_state.posizioni_df.iterrows():
            analisi = str(r.get("Analisi Agenti") or "").strip()
            if not analisi:
                continue
            verd = str(r.get("Verdetto") or "").upper()
            if "APPROVATO" in verd:
                card_cls = "card-ok"
            elif "SCARTATO" in verd:
                card_cls = "card-no"
            elif "RIVEDERE" in verd:
                card_cls = "card-warn"
            else:
                card_cls = "card-wait"

            st.markdown(
                f"""
                <div class="trade-card {card_cls}">
                    <div><strong>{r.get('Asset', '')}</strong> • {r.get('Direzione', '')} • TF {r.get('TF', '')} • R:R {r.get('R:R', 0)}</div>
                    <div style="margin-top:0.5rem;">{analisi.replace(chr(10)+chr(10), '<br><br>').replace(chr(10), '<br>')}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

with col_right:
    st.subheader("💬 Assistente AI")
    st.caption("Scrivi qui per fare domande sulle posizioni inserite a sinistra.")

    chat_box = st.container(height=500, border=True)
    with chat_box:
        for m in st.session_state.chat_messages:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])

    domanda = st.chat_input("Scrivi un messaggio all'assistente...")
    if domanda:
        st.session_state.chat_messages.append({"role": "user", "content": domanda})
        with chat_box:
            with st.chat_message("user"):
                st.markdown(domanda)

        contesto_tabella = st.session_state.posizioni_df.to_markdown(index=False)
        cronologia = "\n".join([f"{x['role'].upper()}: {x['content']}" for x in st.session_state.chat_messages[-6:]])

        prompt_finale = (
            "Sei un assistente di trading pratico e chiaro. Rispondi in italiano.\n"
            f"Posizioni attuali in tabella:\n{contesto_tabella}\n\n"
            f"Conversazione recente:\n{cronologia}\n\n"
            f"Messaggio dell'utente: {domanda}"
        )

        with chat_box:
            with st.chat_message("assistant"):
                with st.spinner("Sto scrivendo la risposta..."):
                    risposta = chiedi_gemini(prompt_finale)
                    st.markdown(risposta)

        st.session_state.chat_messages.append({"role": "assistant", "content": risposta})
