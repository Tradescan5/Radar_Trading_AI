from datetime import datetime
import pandas as pd
import streamlit as st
from google import genai

st.set_page_config(
    page_title="Radar Trading AI",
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
    .info-card {
        background: rgba(15, 23, 42, 0.84);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-left: 4px solid #38BDF8;
        border-radius: 14px;
        padding: 1.1rem 1.25rem;
        margin-top: 0.8rem;
        margin-bottom: 1rem;
    }
    .journal-entry {
        background: rgba(17, 24, 39, 0.82);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-left: 4px solid #10B981;
        border-radius: 12px;
        padding: 0.95rem 1.15rem;
        margin-bottom: 0.8rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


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


# --- STATO APPLICAZIONE ---
if "analisi_idea_out" not in st.session_state:
    st.session_state.analisi_idea_out = ""

if "setup_ai_out" not in st.session_state:
    st.session_state.setup_ai_out = ""

if "chat_msgs" not in st.session_state:
    st.session_state.chat_msgs = [
        {
            "role": "assistant",
            "content": "Ciao! Sono qui per supportarti: chiedimi dubbi operativi, chiarimenti sulle tue idee o spunti sui setup del giorno.",
        }
    ]

if "journal_df" not in st.session_state:
    st.session_state.journal_df = pd.DataFrame(
        columns=["Data/Ora", "Asset", "Direzione", "Timeframe", "Esito / Stato", "Riflessioni & Note"]
    )

# --- HEADER ---
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">● Operative Workspace</div>
        <div class="hero-title">📡 Radar Trading AI</div>
        <div class="hero-sub">Analisi Idee • Setup Consigliati AI • Supporto con Chat AI • Trading Journal</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- SIDEBAR ---
with st.sidebar:
    st.header("🎛️ Gestione Journal")
    uploaded_j = st.file_uploader("📂 Importa Journal (.csv)", type=["csv"])
    if uploaded_j is not None:
        st.session_state.journal_df = pd.read_csv(uploaded_j)
        st.success("Journal caricato!")

    if not st.session_state.journal_df.empty:
        st.download_button(
            "⬇️ Esporta Journal (.csv)",
            data=st.session_state.journal_df.to_csv(index=False).encode("utf-8"),
            file_name="trading_journal.csv",
            mime="text/csv",
            use_container_width=True,
        )

    if st.button("🧹 Svuota chat AI", use_container_width=True):
        st.session_state.chat_msgs = [st.session_state.chat_msgs[0]]
        st.rerun()

# --- 4 CARTELLE PRINCIPALI ---
tab_idee, tab_setup, tab_chat, tab_journal = st.tabs(
    [
        "💡 Analisi Idee",
        "🧭 Setup AI",
        "💬 Chat AI",
        "📓 Trading Journal",
    ]
)

# ==========================================
# CARTELLA 1: ANALISI DELLE IDEE DELL'UTENTE
# ==========================================
with tab_idee:
    st.subheader("💡 Analisi Idee dell'Utente")
    st.caption("Scrivi qui la tua idea operativa: l'AI la esamina evidenziando logica, punti di forza, rischi e cosa osservare.")

    c1, c2, c3 = st.columns([2, 1, 1])
    idea_asset = c1.text_input("Asset", value="XAU/USD", key="t1_asset")
    idea_dir = c2.selectbox("Direzione", ["LONG", "SHORT"], key="t1_dir")
    idea_tf = c3.selectbox("Timeframe", ["M1", "M5", "M15", "M30", "H1", "H4", "D1"], index=2, key="t1_tf")

    idea_desc = st.text_area(
        "La tua idea",
        placeholder="Descrivi cosa stai osservando sul grafico, il contesto e perché valuti questa direzione...",
        height=120,
        key="t1_desc",
    )

    if st.button("🔍 Analizza idea", type="primary", use_container_width=True):
        if not idea_desc.strip():
            st.warning("Scrivi prima la tua idea nel campo di testo.")
        else:
            prompt = (
                "Sei un assistente di analisi per il trading. Valuta in modo chiaro, equilibrato e pratico "
                "questa idea dell'utente:\n"
                f"- Asset: {idea_asset}\n"
                f"- Direzione: {idea_dir}\n"
                f"- Timeframe: {idea_tf}\n"
                f"- Idea: {idea_desc}\n\n"
                "Struttura la risposta in 4 punti brevi:\n"
                "1. **Lettura dell'idea**\n"
                "2. **Punti di forza**\n"
                "3. **Rischi e possibili falsi segnali**\n"
                "4. **Conferme da attendere prima di agire**"
            )
            with st.spinner("Sto analizzando la tua idea..."):
                st.session_state.analisi_idea_out = chiedi_gemini(prompt)

    if st.session_state.analisi_idea_out:
        idea_html = st.session_state.analisi_idea_out.replace("\n", "<br>")
        st.markdown(
            f"""
            <div class="info-card">
                <strong>💡 Risultato Analisi — {idea_asset} ({idea_dir} • {idea_tf})</strong>
                <div style="margin-top:0.6rem;line-height:1.55;">{idea_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ==========================================
# CARTELLA 2: SETUP CONSIGLIATI DALL'AGENTE AI
# ==========================================
with tab_setup:
    st.subheader("🧭 Setup Consigliati dall'Agente AI")
    st.caption("Genera durante la giornata possibili spunti di setup da monitorare in base ai mercati, allo stile e alla sessione.")

    s1, s2, s3 = st.columns([2, 1.2, 1.2])
    setup_assets = s1.multiselect(
        "Strumenti da valutare",
        ["XAU/USD", "GBP/CHF", "EUR/USD", "USD/JPY", "BTC/USD", "NAS100"],
        default=["XAU/USD", "GBP/CHF"],
        key="t2_assets",
    )
    setup_stile = s2.selectbox(
        "Stile operativo",
        ["Intraday / Scalping", "Swing / Intraday", "Breakout & Pullback"],
        key="t2_stile",
    )
    setup_sess = s3.selectbox(
        "Momento della giornata",
        ["Sessione Europea", "Sessione USA / Overlap", "Durante la giornata"],
        key="t2_sess",
    )

    if st.button("✨ Chiedi setup consigliati all'AI", type="primary", use_container_width=True):
        lista_a = ", ".join(setup_assets) if setup_assets else "XAU/USD, EUR/USD"
        prompt_s = (
            "Sei un agente AI di supporto allo studio dei mercati. Proponi in italiano 2 o 3 possibili idee di setup "
            f"da osservare durante la giornata per: {lista_a}.\n"
            f"Stile: {setup_stile} | Contesto temporale: {setup_sess}.\n"
            "Per ciascun setup indica:\n"
            "- **Asset e Direzione** (LONG / SHORT) + **Timeframe**\n"
            "- **Cosa osservare / Trigger** sul grafico\n"
            "- **Invalidazione e gestione del rischio**\n"
            "Ricorda in fondo in una riga che si tratta di spunti di analisi e non di consulenza finanziaria."
        )
        with st.spinner("L'agente AI sta preparando i setup..."):
            st.session_state.setup_ai_out = chiedi_gemini(prompt_s)

    if st.session_state.setup_ai_out:
        setup_html = st.session_state.setup_ai_out.replace("\n", "<br>")
        st.markdown(
            f"""
            <div class="info-card" style="border-left-color:#10B981;">
                <strong>🧭 Setup Suggeriti — {setup_sess} ({setup_stile})</strong>
                <div style="margin-top:0.6rem;line-height:1.55;">{setup_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ==========================================
# CARTELLA 3: SUPPORTO CON CHAT DELL'AI
# ==========================================
with tab_chat:
    st.subheader("💬 Supporto con Chat AI")
    st.caption("Scrivi qui per fare domande, chiarire dubbi o confrontarti con l'assistente AI.")

    chat_area = st.container(height=460, border=True)
    with chat_area:
        for m in st.session_state.chat_msgs:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])

    user_msg = st.chat_input("Scrivi una domanda all'assistente AI...")
    if user_msg:
        st.session_state.chat_msgs.append({"role": "user", "content": user_msg})
        with chat_area:
            with st.chat_message("user"):
                st.markdown(user_msg)

        storia = "\n".join([f"{x['role'].upper()}: {x['content']}" for x in st.session_state.chat_msgs[-6:]])
        prompt_c = (
            "Sei un assistente AI di supporto per il trading. Rispondi in italiano in modo chiaro, utile e diretto.\n"
            f"Ultima analisi idea utente: {st.session_state.analisi_idea_out or 'Nessuna'}\n"
            f"Ultimi setup consigliati: {st.session_state.setup_ai_out or 'Nessuno'}\n\n"
            f"Conversazione recente:\n{storia}\n\n"
            f"Domanda utente: {user_msg}"
        )

        with chat_area:
            with st.chat_message("assistant"):
                with st.spinner("Sto scrivendo..."):
                    reply = chiedi_gemini(prompt_c)
                    st.markdown(reply)

        st.session_state.chat_msgs.append({"role": "assistant", "content": reply})

# ==========================================
# CARTELLA 4: TRADING JOURNAL
# ==========================================
with tab_journal:
    st.subheader("📓 Trading Journal")
    st.caption("Annota le tue operazioni, le emozioni, l'esito e le lezioni apprese durante la giornata.")

    with st.form("form_journal", clear_on_submit=True):
        j1, j2, j3, j4 = st.columns([1.6, 1, 1, 1.2])
        j_asset = j1.text_input("Asset", placeholder="Es. XAU/USD")
        j_dir = j2.selectbox("Direzione", ["LONG", "SHORT"])
        j_tf = j3.selectbox("Timeframe", ["M1", "M5", "M15", "M30", "H1", "H4", "D1"], index=2)
        j_esito = j4.selectbox(
            "Esito / Stato",
            ["Aperta", "Chiusa in profitto", "Chiusa in perdita", "Breakeven", "Osservazione"],
        )

        j_note = st.text_area(
            "Appunti e riflessioni sul journal",
            placeholder="Scrivi come è andata l'esecuzione, se hai seguito il piano o cosa migliorare...",
            height=95,
        )
        salva_nota = st.form_submit_button("💾 Salva voce nel Journal", type="primary", use_container_width=True)

        if salva_nota:
            if not j_asset.strip() and not j_note.strip():
                st.warning("Inserisci almeno un asset o una nota.")
            else:
                nuova = pd.DataFrame(
                    [
                        {
                            "Data/Ora": datetime.now().strftime("%d/%m/%Y %H:%M"),
                            "Asset": j_asset.strip().upper() or "-",
                            "Direzione": j_dir,
                            "Timeframe": j_tf,
                            "Esito / Stato": j_esito,
                            "Riflessioni & Note": j_note.strip(),
                        }
                    ]
                )
                st.session_state.journal_df = pd.concat(
                    [st.session_state.journal_df, nuova], ignore_index=True
                )
                st.success("Voce aggiunta al Trading Journal!")

    st.write("")
    st.markdown("### Cronologia Journal")
    if st.session_state.journal_df.empty:
        st.info("Il tuo Trading Journal è ancora vuoto. Aggiungi la prima voce qui sopra.")
    else:
        for _, row in st.session_state.journal_df.iloc[::-1].iterrows():
            data_ora = str(row.get("Data/Ora", ""))
            asset_j = str(row.get("Asset", ""))
            dir_j = str(row.get("Direzione", ""))
            tf_j = str(row.get("Timeframe", ""))
            esito_j = str(row.get("Esito / Stato", ""))
            note_j = str(row.get("Riflessioni & Note", "")).replace("\n", "<br>")

            st.markdown(
                f"""
                <div class="journal-entry">
                    <div>
                        <strong>{asset_j}</strong> • {dir_j} • TF {tf_j} •
                        <strong>{esito_j}</strong>
                        <span style="float:right;color:#94A3B8;font-size:0.85rem;">{data_ora}</span>
                    </div>
                    <div style="margin-top:0.5rem;color:#E2E8F0;">{note_j}</div>
                </div>
                """,
                unsafe_allow_html=True,
