import calendar
from datetime import date, datetime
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

# --- PALETTE CROMATICA & STILE VISIVO AVANZATO ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #050811;
        background-image:
            radial-gradient(circle at 10% 12%, rgba(0, 229, 168, 0.16), transparent 36%),
            radial-gradient(circle at 88% 15%, rgba(56, 189, 248, 0.16), transparent 38%),
            radial-gradient(circle at 50% 92%, rgba(168, 85, 247, 0.14), transparent 44%);
        background-attachment: fixed;
    }

    .block-container {
        padding-top: 1.35rem;
        padding-bottom: 2.5rem;
    }

    .hero-banner {
        background: linear-gradient(125deg, rgba(15, 23, 42, 0.92) 0%, rgba(23, 37, 64, 0.85) 55%, rgba(30, 27, 75, 0.82) 100%);
        backdrop-filter: blur(14px);
        border: 1px solid rgba(99, 179, 237, 0.24);
        border-radius: 20px;
        padding: 1.45rem 1.7rem;
        margin-bottom: 1.35rem;
        box-shadow: 0 16px 38px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.06);
    }

    .hero-badge {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #2EF2B8;
        background: linear-gradient(90deg, rgba(16, 185, 129, 0.18), rgba(56, 189, 248, 0.14));
        border: 1px solid rgba(46, 242, 184, 0.42);
        padding: 4px 12px;
        border-radius: 999px;
        margin-bottom: 0.6rem;
    }

    .hero-title {
        font-size: 1.9rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FFFFFF 0%, #BAE6FD 55%, #A7F3D0 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.2;
    }

    .hero-sub {
        font-size: 0.95rem;
        color: #94A3B8;
        margin-top: 0.4rem;
    }

    /* Tabs colorate e moderne */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.55rem;
        background: rgba(15, 23, 42, 0.68);
        padding: 0.4rem;
        border-radius: 14px;
        border: 1px solid rgba(148, 163, 184, 0.16);
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 0.55rem 1rem;
        font-weight: 600;
        color: #CBD5E1;
        background: transparent;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.24), rgba(56, 189, 248, 0.22)) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(56, 189, 248, 0.45) !important;
    }

    /* Pulsanti principali con gradiente */
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(135deg, #059669 0%, #0284C7 100%);
        color: #FFFFFF;
        border: 1px solid rgba(125, 211, 252, 0.35);
        font-weight: 700;
        border-radius: 11px;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }

    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 20px rgba(14, 165, 233, 0.32);
    }

    /* Caselle calendario */
    .cal-day-box {
        background: linear-gradient(160deg, rgba(15, 23, 42, 0.85), rgba(20, 30, 52, 0.75));
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        padding: 0.5rem 0.6rem;
        min-height: 66px;
        margin-bottom: 0.25rem;
        transition: border-color 0.15s ease, transform 0.15s ease;
    }

    .cal-day-today {
        border-color: #38BDF8;
        background: linear-gradient(160deg, rgba(14, 165, 233, 0.20), rgba(15, 23, 42, 0.88));
        box-shadow: inset 0 0 0 1px rgba(56, 189, 248, 0.45);
    }

    .cal-day-has-entry {
        background: linear-gradient(160deg, rgba(16, 185, 129, 0.18), rgba(15, 23, 42, 0.86));
        border-color: rgba(52, 211, 153, 0.52);
    }

    .cal-day-selected {
        border-color: #F59E0B;
        background: linear-gradient(160deg, rgba(245, 158, 11, 0.20), rgba(15, 23, 42, 0.88));
        box-shadow: inset 0 0 0 1px rgba(251, 191, 36, 0.65);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

MESI_IT = {
    1: "Gennaio",
    2: "Febbraio",
    3: "Marzo",
    4: "Aprile",
    5: "Maggio",
    6: "Giugno",
    7: "Luglio",
    8: "Agosto",
    9: "Settembre",
    10: "Ottobre",
    11: "Novembre",
    12: "Dicembre",
}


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
oggi_reale = date.today()

if "analisi_idea_out" not in st.session_state:
    st.session_state.analisi_idea_out = ""

if "setup_ai_out" not in st.session_state:
    st.session_state.setup_ai_out = ""

if "chat_msgs" not in st.session_state:
    st.session_state.chat_msgs = [
        {
            "role": "assistant",
            "content": "Ciao! Sono qui per supportarti: chiedimi dubbi operativi, chiarimenti sulle tue idee o spunti sui setup in tempo reale.",
        }
    ]

if "journal_df" not in st.session_state:
    st.session_state.journal_df = pd.DataFrame(
        columns=["Data", "Ora", "Asset", "Direzione", "Timeframe", "Esito / Stato", "Riflessioni & Note"]
    )

if "cal_anno" not in st.session_state:
    st.session_state.cal_anno = oggi_reale.year

if "cal_mese" not in st.session_state:
    st.session_state.cal_mese = oggi_reale.month

if "giorno_selezionato" not in st.session_state:
    st.session_state.giorno_selezionato = oggi_reale.isoformat()

# --- HEADER ---
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">● Operative Workspace</div>
        <div class="hero-title">📡 Radar Trading AI</div>
        <div class="hero-sub">Analisi Idee • Setup AI in Tempo Reale • Supporto con Chat AI • Trading Journal a Calendario</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- SIDEBAR ---
with st.sidebar:
    st.header("🎛️ Gestione Journal")
    uploaded_j = st.file_uploader("📂 Importa Journal (.csv)", type=["csv"])
    if uploaded_j is not None:
        df_imp = pd.read_csv(uploaded_j)
        if "Data" not in df_imp.columns and "Data/Ora" in df_imp.columns:
            parti = df_imp["Data/Ora"].astype(str).str.split(" ", n=1, expand=True)
            df_imp["Data"] = parti[0]
            df_imp["Ora"] = parti[1] if parti.shape[1] > 1 else ""
        st.session_state.journal_df = df_imp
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
    st.caption("Scrivi l'asset e la tua idea operativa, imposta Entry, Stop Loss e Take Profit e ricevi una valutazione completa.")

    c1, c2, c3 = st.columns([2, 1, 1])
    idea_asset = c1.text_input("Asset", placeholder="Es. XAU/USD, GBP/CHF, BTC/USD ~47800...", key="t1_asset")
    idea_dir = c2.selectbox("Direzione", ["LONG", "SHORT"], key="t1_dir")
    idea_tf = c3.selectbox("Timeframe", ["M1", "M5", "M15", "M30", "H1", "H4", "D1"], index=2, key="t1_tf")

    l1, l2, l3 = st.columns(3)
    idea_entry = l1.number_input("Entry", value=0.0, format="%.5f", key="t1_entry")
    idea_sl = l2.number_input("Stop Loss", value=0.0, format="%.5f", key="t1_sl")
    idea_tp = l3.number_input("Take Profit", value=0.0, format="%.5f", key="t1_tp")

    idea_desc = st.text_area(
        "La tua idea",
        placeholder="Descrivi cosa stai osservando sul grafico, il contesto e perché valuti questa direzione...",
        height=120,
        key="t1_desc",
    )

    if st.button("🔍 Analizza idea", type="primary", use_container_width=True):
        if not idea_asset.strip() and not idea_desc.strip():
            st.warning("Inserisci l'asset e descrivi la tua idea.")
        else:
            asset_pulito = idea_asset.strip() or "Non specificato"
            prompt = (
                "Sei un assistente di analisi per il trading. Valuta in modo chiaro, equilibrato e pratico "
                "questa idea dell'utente:\n"
                f"- Asset: {asset_pulito}\n"
                f"- Direzione: {idea_dir}\n"
                f"- Timeframe: {idea_tf}\n"
                f"- Entry inserito: {idea_entry}\n"
                f"- Stop Loss inserito: {idea_sl}\n"
                f"- Take Profit inserito: {idea_tp}\n"
                f"- Idea: {idea_desc}\n\n"
                "REGOLA SUI PREZZI: Non inventare mai quotazioni attuali di mercato o livelli numerici "
                "che non sono stati forniti dall'utente. Se Entry, SL o TP sono pari a 0.0, segnalalo "
                "chiaramente senza inventare prezzi a caso.\n\n"
                "Struttura la risposta in 4 punti brevi:\n"
                "1. **Lettura dell'idea e coerenza dei livelli (Entry / SL / TP)**\n"
                "2. **Punti di forza**\n"
                "3. **Rischi e possibili falsi segnali**\n"
                "4. **Conferme da attendere prima di agire**"
            )
            with st.spinner("Sto analizzando la tua idea..."):
                st.session_state.analisi_idea_out = chiedi_gemini(prompt)

    if st.session_state.analisi_idea_out:
        with st.container(border=True):
            titolo_asset = idea_asset.strip() or "Asset"
            st.markdown(
                f"### 💡 Risultato Analisi — {titolo_asset} ({idea_dir} • {idea_tf})  \n"
                f"`Entry: {idea_entry}` • `SL: {idea_sl}` • `TP: {idea_tp}`"
            )
            st.markdown(st.session_state.analisi_idea_out)

# ==========================================
# CARTELLA 2: SETUP CONSIGLIATI DALL'AGENTE AI
# ==========================================
with tab_setup:
    st.subheader("🧭 Setup Consigliati dall'Agente AI")
    st.caption(
        "Scrivi l'asset (puoi includere anche il prezzo attuale, es. `BTC/USD ~47800`) e scegli lo stile operativo: "
        "l'analisi viene elaborata in tempo reale indicando Entry, Stop Loss e Take Profit in base alle confluenze."
    )

    adesso_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    st.caption(f"🕒 Riferimento temporale analisi in tempo reale: **{adesso_str}**")

    s1, s2 = st.columns([2, 1.3])
    setup_asset = s1.text_input(
        "Asset",
        placeholder="Scrivi l'asset (es. XAU/USD, GBP/CHF, BTC/USD ~47800...)",
        key="t2_asset",
    )
    setup_stile = s2.selectbox(
        "Stile operativo",
        ["Intraday / Scalping", "Swing / Intraday", "Breakout & Pullback"],
        key="t2_stile",
    )

    if st.button("✨ Genera setup in tempo reale", type="primary", use_container_width=True):
        if not setup_asset.strip():
            st.warning("Scrivi prima l'asset da analizzare.")
        else:
            asset_target = setup_asset.strip()
            prompt_s = (
                "Sei un agente AI di analisi tecnica operativa in tempo reale. Analizza lo strumento "
                f"**{asset_target}** con stile **{setup_stile}** tenendo conto del momento attuale "
                f"({adesso_str}).\n"
                "REGOLA FONDAMENTALE SUI PREZZI: Non hai accesso a un feed di quotazioni live autonomo. "
                "Se l'utente ha scritto un prezzo o una fascia numerica nel campo Asset, usa ESCLUSIVAMENTE "
                "quel riferimento per strutturare Entry, Stop Loss e Take Profit in scala con quel valore. "
                "Se invece non ha scritto alcun numero di prezzo, NON inventare cifre arbitrarie o fuori scala: "
                "indica Entry, Stop Loss e Take Profit come zone strutturali / livelli chiave da verificare sul grafico "
                "e invita a indicare il prezzo attuale per ottenere livelli numerici precisi.\n\n"
                "Fornisci una proposta strutturata che includa:\n"
                "- **Direzione** (LONG o SHORT) e **Timeframe** consigliato\n"
                "- **Confluenze tecniche** (struttura di mercato, zone di liquidità/supporto/resistenza, momentum)\n"
                "- **Entry**, **Stop Loss** e **Take Profit** coerenti con le confluenze\n"
                "- **Condizione di invalidazione**\n"
                "Chiudi con una breve riga indicando che si tratta di spunti di studio e analisi e non di consulenza finanziaria."
            )
            with st.spinner(f"Analisi in tempo reale su {asset_target} in corso..."):
                st.session_state.setup_ai_out = chiedi_gemini(prompt_s)

    if st.session_state.setup_ai_out:
        with st.container(border=True):
            asset_mostrato = setup_asset.strip() or "Asset"
            st.markdown(f"### 🧭 Setup in Tempo Reale — {asset_mostrato} ({setup_stile})")
            st.markdown(st.session_state.setup_ai_out)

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
            "Sei un assistente AI di supporto per il trading. Rispondi in italiano in modo chiaro, utile e diretto. "
            "Non inventare prezzi di mercato in tempo reale se non forniti dall'utente.\n"
            f"Data/ora attuale: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
            f"Ultima analisi idea utente: {st.session_state.analisi_idea_out or 'Nessuna'}\n"
            f"Ultimo setup AI: {st.session_state.setup_ai_out or 'Nessuno'}\n\n"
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
# CARTELLA 4: TRADING JOURNAL CON CALENDARIO
# ==========================================
with tab_journal:
    st.subheader("📓 Trading Journal — Calendario in Tempo Reale")
    st.caption("Naviga tra i giorni del calendario, clicca su una casella per ispezionare o aggiungere note per quel giorno.")

    oggi_live = date.today()

    nav1, nav2, nav3, nav4 = st.columns([1, 2.5, 1, 1.2])
    if nav1.button("◀ Mese prec.", use_container_width=True):
        if st.session_state.cal_mese == 1:
            st.session_state.cal_mese = 12
            st.session_state.cal_anno -= 1
        else:
            st.session_state.cal_mese -= 1
        st.rerun()

    nome_mese = MESI_IT.get(st.session_state.cal_mese, "")
    nav2.markdown(
        f"<h4 style='text-align:center;margin:0.2rem 0;color:#7DD3FC;'>📅 {nome_mese} {st.session_state.cal_anno}</h4>",
        unsafe_allow_html=True,
    )

    if nav3.button("Mese succ. ▶", use_container_width=True):
        if st.session_state.cal_mese == 12:
            st.session_state.cal_mese = 1
            st.session_state.cal_anno += 1
        else:
            st.session_state.cal_mese += 1
        st.rerun()

    if nav4.button("📍 Oggi", use_container_width=True):
        st.session_state.cal_anno = oggi_live.year
        st.session_state.cal_mese = oggi_live.month
        st.session_state.giorno_selezionato = oggi_live.isoformat()
        st.rerun()

    df_j = st.session_state.journal_df
    conteggio_giorni = {}
    if not df_j.empty and "Data" in df_j.columns:
        conteggio_giorni = df_j["Data"].astype(str).value_counts().to_dict()

    giorni_sett = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"]
    cols_hdr = st.columns(7)
    for idx_g, g_nome in enumerate(giorni_sett):
        cols_hdr[idx_g].markdown(
            f"<div style='text-align:center;font-weight:700;color:#38BDF8;padding:0.25rem 0;'>{g_nome}</div>",
            unsafe_allow_html=True,
        )

    cal_matrix = calendar.monthcalendar(st.session_state.cal_anno, st.session_state.cal_mese)
    for settimana in cal_matrix:
        cols_week = st.columns(7)
        for idx_col, giorno_num in enumerate(settimana):
            with cols_week[idx_col]:
                if giorno_num == 0:
                    st.markdown("<div class='cal-day-box' style='opacity:0.22;'></div>", unsafe_allow_html=True)
                else:
                    data_obj = date(st.session_state.cal_anno, st.session_state.cal_mese, giorno_num)
                    iso_str = data_obj.isoformat()
                    n_voci = int(conteggio_giorni.get(iso_str, 0))
                    is_today = data_obj == oggi_live
                    is_selected = st.session_state.giorno_selezionato == iso_str

                    classi_box = ["cal-day-box"]
                    if is_today:
                        classi_box.append("cal-day-today")
                    if n_voci > 0:
                        classi_box.append("cal-day-has-entry")
                    if is_selected:
                        classi_box.append("cal-day-selected")

                    badge_oggi = " <span style='color:#38BDF8;font-size:0.72rem;'>• OGGI</span>" if is_today else ""
                    badge_voci = (
                        f"<div style='font-size:0.76rem;color:#34D399;font-weight:600;margin-top:0.25rem;'>📝 {n_voci} {'voce' if n_voci == 1 else 'voci'}</div>"
                        if n_voci > 0
                        else "<div style='font-size:0.72rem;color:#64748B;margin-top:0.25rem;'>—</div>"
                    )

                    st.markdown(
                        f"<div class='{' '.join(classi_box)}'>"
                        f"<div style='font-weight:700;font-size:0.94rem;color:#F8FAFC;'>{giorno_num}{badge_oggi}</div>"
                        f"{badge_voci}"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        "Seleziona" if not is_selected else "✓ Selezionato",
                        key=f"btn_day_{iso_str}",
                        use_container_width=True,
                    ):
                        st.session_state.giorno_selezionato = iso_str
                        st.rerun()

    st.write("")
    giorno_att_str = st.session_state.giorno_selezionato
    try:
        giorno_att_obj = date.fromisoformat(giorno_att_str)
    except ValueError:
        giorno_att_obj = oggi_live
        giorno_att_str = oggi_live.isoformat()

    st.markdown(f"### ✍️ Nuova voce per il giorno **{giorno_att_obj.strftime('%d/%m/%Y')}**")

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
            height=90,
        )
        salva_nota = st.form_submit_button("💾 Salva voce nel giorno selezionato", type="primary", use_container_width=True)

        if salva_nota:
            if not j_asset.strip() and not j_note.strip():
                st.warning("Inserisci almeno un asset o una nota.")
            else:
                nuova = pd.DataFrame(
                    [
                        {
                            "Data": giorno_att_str,
                            "Ora": datetime.now().strftime("%H:%M"),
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
                st.success(f"Voce salvata per il {giorno_att_obj.strftime('%d/%m/%Y')}!")
                st.rerun()

    st.write("")
    mostra_solo_giorno = st.checkbox(
        f"Mostra solo le voci del {giorno_att_obj.strftime('%d/%m/%Y')}",
        value=True,
        key="chk_solo_giorno",
    )

    st.markdown("### Cronologia Journal")
    if st.session_state.journal_df.empty:
        st.info("Nessuna voce presente nel Trading Journal. Seleziona una casella del calendario e aggiungi la prima nota.")
    else:
        df_mostra = st.session_state.journal_df.copy()
        if mostra_solo_giorno and "Data" in df_mostra.columns:
            df_mostra = df_mostra[df_mostra["Data"].astype(str) == giorno_att_str]

        if df_mostra.empty:
            st.info(f"Nessuna voce salvata per il {giorno_att_obj.strftime('%d/%m/%Y')}.")
        else:
            for _, row in df_mostra.iloc[::-1].iterrows():
                with st.container(border=True):
                    st.markdown(
                        f"**{row.get('Asset', '')}** • {row.get('Direzione', '')} • TF {row.get('Timeframe', '')} • "
                        f"**{row.get('Esito / Stato', '')}** — *{row.get('Data', '')} {row.get('Ora', '')}*"
                    )
                    st.markdown(str(row.get("Riflessioni & Note", ""))
