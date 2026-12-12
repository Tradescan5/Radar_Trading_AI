import calendar
from datetime import date, datetime
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from google import genai

st.set_page_config(
    page_title="Radar Trading AI",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODEL_NAME = "gemini-3.5-flash-lite"

# --- STILE AD ALTO CONTRASTO ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #060913;
        background-image:
            radial-gradient(circle at 12% 10%, rgba(16, 185, 129, 0.14), transparent 36%),
            radial-gradient(circle at 88% 14%, rgba(56, 189, 248, 0.14), transparent 38%),
            radial-gradient(circle at 50% 92%, rgba(139, 92, 246, 0.12), transparent 45%);
        background-attachment: fixed;
        color: #F8FAFC;
    }

    .block-container {
        padding-top: 1.3rem;
        padding-bottom: 2.5rem;
    }

    p, li, span, label, .stMarkdown, .stCaption {
        color: #E2E8F0;
    }

    h1, h2, h3, h4 {
        color: #FFFFFF !important;
    }

    .hero-banner {
        background: linear-gradient(125deg, #0F172A 0%, #162447 55%, #1E1B4B 100%);
        border: 1px solid #38BDF8;
        border-radius: 18px;
        padding: 1.4rem 1.7rem;
        margin-bottom: 1.3rem;
        box-shadow: 0 14px 34px rgba(0, 0, 0, 0.6);
    }

    .hero-badge {
        display: inline-block;
        font-size: 0.75rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #06281E;
        background-color: #34D399;
        padding: 4px 12px;
        border-radius: 999px;
        margin-bottom: 0.6rem;
    }

    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0;
        line-height: 1.2;
    }

    .hero-sub {
        font-size: 0.96rem;
        color: #CBD5E1;
        margin-top: 0.4rem;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.55rem;
        background-color: #0F172A;
        padding: 0.45rem;
        border-radius: 14px;
        border: 1px solid #334155;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 0.55rem 1.05rem;
        font-weight: 700;
        color: #CBD5E1 !important;
        background-color: #1E293B;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #10B981 0%, #0284C7 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid #7DD3FC !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    textarea {
        background-color: #111827 !important;
        color: #FFFFFF !important;
        border: 1px solid #475569 !important;
        border-radius: 10px !important;
    }

    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within,
    textarea:focus {
        border-color: #38BDF8 !important;
        box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.25) !important;
    }

    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(135deg, #10B981 0%, #0EA5E9 100%);
        color: #FFFFFF !important;
        border: 1px solid #BAE6FD;
        font-weight: 800;
        border-radius: 11px;
    }

    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {
        filter: brightness(1.08);
    }

    .cal-day-box {
        background-color: #111827;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 0.5rem 0.6rem;
        min-height: 66px;
        margin-bottom: 0.25rem;
    }

    .cal-day-today {
        border: 2px solid #38BDF8;
        background-color: #0C2D48;
    }

    .cal-day-has-entry {
        background-color: #062E22;
        border: 1.5px solid #34D399;
    }

    .cal-day-selected {
        border: 2px solid #FBBF24;
        background-color: #2E2106;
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

TF_TO_TV_INTERVAL = {
    "M1": "1",
    "M5": "5",
    "M15": "15",
    "M30": "30",
    "H1": "60",
    "H4": "240",
    "D1": "1D",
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


def normalizza_simbolo_tv(simbolo: str) -> str:
    s = (simbolo or "").strip().upper()
    if not s:
        return "BINANCE:BTCUSDT"
    # Rimuove eventuali note tra parentesi o dopo ~
    s = s.split("(")[0].split("~")[0].strip()
    mappa_rapida = {
        "BTC/USD": "BINANCE:BTCUSDT",
        "BTCUSD": "BINANCE:BTCUSDT",
        "XAU/USD": "OANDA:XAUUSD",
        "XAUUSD": "OANDA:XAUUSD",
        "GBP/CHF": "FX:GBPCHF",
        "GBPCHF": "FX:GBPCHF",
        "EUR/USD": "FX:EURUSD",
        "EURUSD": "FX:EURUSD",
        "USD/JPY": "FX:USDJPY",
        "USDJPY": "FX:USDJPY",
    }
    if s in mappa_rapida:
        return mappa_rapida[s]
    if ":" not in s:
        s_clean = s.replace("/", "")
        if "BTC" in s_clean or "ETH" in s_clean or "SOL" in s_clean:
            return f"BINANCE:{s_clean}"
        if "XAU" in s_clean or "XAG" in s_clean:
            return f"OANDA:{s_clean}"
        if len(s_clean) == 6 and s_clean.isalpha():
            return f"FX:{s_clean}"
    return s


def mostra_grafico_tradingview(
    simbolo: str,
    tf: str = "M15",
    entry: float = 0.0,
    sl: float = 0.0,
    tp: float = 0.0,
    altezza: int = 440,
    uid: str = "tv_main",
):
    tv_symbol = normalizza_simbolo_tv(simbolo)
    interval = TF_TO_TV_INTERVAL.get(tf, "15")

    linee_js = []
    if entry and float(entry) > 0:
        linee_js.append(
            f"chart.createShape({{time: now}}, {{shape: 'horizontal_line', price: {float(entry)}, text: 'ENTRY {float(entry)}', overrides: {{linecolor: '#38BDF8', linewidth: 2, textcolor: '#38BDF8'}}}});"
        )
    if sl and float(sl) > 0:
        linee_js.append(
            f"chart.createShape({{time: now}}, {{shape: 'horizontal_line', price: {float(sl)}, text: 'SL {float(sl)}', overrides: {{linecolor: '#F87171', linewidth: 2, textcolor: '#F87171'}}}});"
        )
    if tp and float(tp) > 0:
        linee_js.append(
            f"chart.createShape({{time: now}}, {{shape: 'horizontal_line', price: {float(tp)}, text: 'TP {float(tp)}', overrides: {{linecolor: '#34D399', linewidth: 2, textcolor: '#34D399'}}}});"
        )

    blocco_linee = "\n".join(linee_js)
    script_disegno = ""
    if blocco_linee:
        script_disegno = f"""
        setTimeout(() => {{
            try {{
                const tvEl = document.getElementById('{uid}');
                const chart = tvEl && tvEl.chart ? tvEl.chart() : null;
                const now = Math.floor(Date.now() / 1000);
                if (chart && chart.createShape) {{
                    {blocco_linee}
                }}
            }} catch (err) {{
                console.log('Overlay livelli:', err);
            }}
        }}, 2200);
        """

    html_code = f"""
    <div style="height:{altezza}px;width:100%;border-radius:14px;overflow:hidden;border:1px solid #334155;background:#0F172A;">
      <script type="module" src="https://widgets.tradingview-widget.com/w/en/tv-advanced-chart.js"></script>
      <tv-advanced-chart
        id="{uid}"
        symbol="{tv_symbol}"
        interval="{interval}"
        theme="dark"
        autosize
        style="width:100%;height:100%;"
      ></tv-advanced-chart>
    </div>
    <script>
      {script_disegno}
    </script>
    """
    components.html(html_code, height=altezza + 12)


oggi_reale = date.today()

if "analisi_idea_out" not in st.session_state:
    st.session_state.analisi_idea_out = ""

if "setup_ai_out" not in st.session_state:
    st.session_state.setup_ai_out = ""

if "setup_entry_vis" not in st.session_state:
    st.session_state.setup_entry_vis = 0.0

if "setup_sl_vis" not in st.session_state:
    st.session_state.setup_sl_vis = 0.0

if "setup_tp_vis" not in st.session_state:
    st.session_state.setup_tp_vis = 0.0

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
        <div class="hero-badge">● Live Market Desk</div>
        <div class="hero-title">📡 Radar Trading AI</div>
        <div class="hero-sub">Grafico TradingView in Tempo Reale • Setup AI con Livelli a Grafico • Analisi Idee • Chat AI • Journal</div>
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
    st.caption("Scrivi l'asset e la tua idea operativa, imposta Entry, Stop Loss e Take Profit e visualizza i livelli sul grafico TradingView.")

    c1, c2, c3 = st.columns([2, 1, 1])
    idea_asset = c1.text_input("Asset / Simbolo", value="BINANCE:BTCUSDT", placeholder="Es. BINANCE:BTCUSDT, OANDA:XAUUSD, FX:GBPCHF...", key="t1_asset")
    idea_dir = c2.selectbox("Direzione", ["LONG", "SHORT"], key="t1_dir")
    idea_tf = c3.selectbox("Timeframe", ["M1", "M5", "M15", "M30", "H1", "H4", "D1"], index=2, key="t1_tf")

    l1, l2, l3 = st.columns(3)
    idea_entry = l1.number_input("Entry", value=0.0, format="%.5f", key="t1_entry")
    idea_sl = l2.number_input("Stop Loss", value=0.0, format="%.5f", key="t1_sl")
    idea_tp = l3.number_input("Take Profit", value=0.0, format="%.5f", key="t1_tp")

    mostra_grafico_tradingview(
        simbolo=idea_asset,
        tf=idea_tf,
        entry=idea_entry,
        sl=idea_sl,
        tp=idea_tp,
        altezza=420,
        uid="tv_idee",
    )

    idea_desc = st.text_area(
        "La tua idea",
        placeholder="Descrivi cosa stai osservando sul grafico, il contesto e perché valuti questa direzione...",
        height=110,
        key="t1_desc",
    )

    if st.button("🔍 Analizza idea", type="primary", use_container_width=True):
        if not idea_asset.strip() and not idea_desc.strip():
            st.warning("Inserisci l'asset e descrivi la tua idea.")
        else:
            asset_pulito = idea_asset.strip() or "Non specificato"
            prompt = (
                "Sei un assistente di analisi per il trading. Valuta in modo diretto, chiaro e pratico "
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
                "senza inventare cifre a caso.\n\n"
                "Rispondi con quattro punti brevi e concreti:\n"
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
                f"**Entry:** `{idea_entry}` • **Stop Loss:** `{idea_sl}` • **Take Profit:** `{idea_tp}`"
            )
            st.markdown(st.session_state.analisi_idea_out)

# ==========================================
# CARTELLA 2: SETUP CONSIGLIATI DALL'AGENTE AI
# ==========================================
with tab_setup:
    st.subheader("🧭 Setup Consigliati dall'Agente AI in Tempo Reale")
    st.caption(
        "Osserva il grafico TradingView in tempo reale, scrivi l'asset (consigliato includere il prezzo attuale visibile sul chart, "
        "es. `BINANCE:BTCUSDT ~47800`) e scegli lo stile operativo: ricevi setup validi con motivazione breve, Ingresso, Stop Loss e Take Profit."
    )

    adesso_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    st.caption(f"🕒 Analisi in tempo reale — Riferimento: **{adesso_str}**")

    s1, s2, s3 = st.columns([2, 1.2, 0.9])
    setup_asset = s1.text_input(
        "Asset / Simbolo",
        value="BINANCE:BTCUSDT",
        placeholder="Es. BINANCE:BTCUSDT ~47800, OANDA:XAUUSD...",
        key="t2_asset",
    )
    setup_stile = s2.selectbox(
        "Stile operativo",
        ["Intraday / Scalping", "Swing / Intraday", "Breakout & Pullback"],
        key="t2_stile",
    )
    setup_tf = s3.selectbox(
        "Timeframe grafico",
        ["M1", "M5", "M15", "M30", "H1", "H4", "D1"],
        index=2,
        key="t2_tf",
    )

    # Campi per illustrare direttamente a grafico i livelli del setup
    v1, v2, v3 = st.columns(3)
    vis_entry = v1.number_input(
        "Illustra Ingresso su grafico",
        value=float(st.session_state.setup_entry_vis),
        format="%.5f",
        key="t2_vis_entry",
    )
    vis_sl = v2.number_input(
        "Illustra Stop Loss su grafico",
        value=float(st.session_state.setup_sl_vis),
        format="%.5f",
        key="t2_vis_sl",
    )
    vis_tp = v3.number_input(
        "Illustra Take Profit su grafico",
        value=float(st.session_state.setup_tp_vis),
        format="%.5f",
        key="t2_vis_tp",
    )

    mostra_grafico_tradingview(
        simbolo=setup_asset,
        tf=setup_tf,
        entry=vis_entry,
        sl=vis_sl,
        tp=vis_tp,
        altezza=450,
        uid="tv_setup",
    )

    if st.button("✨ Genera setup in tempo reale", type="primary", use_container_width=True):
        if not setup_asset.strip():
            st.warning("Scrivi prima l'asset da analizzare.")
        else:
            asset_target = setup_asset.strip()
            prompt_s = (
                "Sei un agente AI operativo di trading. Analizza **{asset_target}** con stile **{setup_stile}** "
                f"su timeframe **{setup_tf}** alla data/ora **{adesso_str}**.\n"
                "REGOLA SUI PREZZI: Non hai un feed live autonomo. Se l'utente ha indicato un prezzo o una fascia "
                "numerica nell'asset, usa ESCLUSIVAMENTE quel riferimento per indicare valori numerici concreti e "
                "coerenti con la direzione (LONG o SHORT). Se l'utente NON ha indicato alcun prezzo numerico, NON "
                "inventare cifre a caso o fuori scala: indica i livelli come zone strutturali da verificare sul "
                "grafico e invita a inserire il prezzo attuale letto sul grafico per avere valori numerici precisi.\n\n"
                "Comunica setup validi in modo sintetico e diretto usando esattamente questa struttura per ogni setup:\n"
                "- **Setup & Direzione** (LONG / SHORT, Timeframe)\n"
                "- **Motivazione breve** (2-3 righe su struttura e confluenze)\n"
                "- **Ingresso:** ...\n"
                "- **Stop Loss:** ...\n"
                "- **Take Profit:** ...\n"
                "Chiudi con una breve riga che ricorda che si tratta di spunti di analisi e non di consulenza finanziaria."
            ).format(
                asset_target=asset_target,
                setup_stile=setup_stile,
                setup_tf=setup_tf,
                adesso_str=adesso_str,
            )
            with st.spinner(f"Elaborazione setup su {asset_target}..."):
                st.session_state.setup_ai_out = chiedi_gemini(prompt_s)

    if st.session_state.setup_ai_out:
        with st.container(border=True):
            asset_mostrato = setup_asset.strip() or "Asset"
            st.markdown(f"### 🧭 Setup Validi — {asset_mostrato} ({setup_stile} • {setup_tf})")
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
        f"<h4 style='text-align:center;margin:0.2rem 0;color:#38BDF8;'>📅 {nome_mese} {st.session_state.cal_anno}</h4>",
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
            f"<div style='text-align:center;font-weight:800;color:#7DD3FC;padding:0.25rem 0;'>{g_nome}</div>",
            unsafe_allow_html=True,
        )

    cal_matrix = calendar.monthcalendar(st.session_state.cal_anno, st.session_state.cal_mese)
    for settimana in cal_matrix:
        cols_week = st.columns(7)
        for idx_col, giorno_num in enumerate(settimana):
            with cols_week[idx_col]:
                if giorno_num == 0:
                    st.markdown("<div class='cal-day-box' style='opacity:0.25;'></div>", unsafe_allow_html=True)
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

                    badge_oggi = " <span style='color:#38BDF8;font-size:0.74rem;font-weight:800;'>• OGGI</span>" if is_today else ""
                    badge_voci = (
                        f"<div style='font-size:0.78rem;color:#34D399;font-weight:700;margin-top:0.25rem;'>📝 {n_voci} {'voce' if n_voci == 1 else 'voci'}</div>"
                        if n_voci > 0
                        else "<div style='font-size:0.74rem;color:#94A3B8;margin-top:0.25rem;'>—</div>"
                    )

                    st.markdown(
                        f"<div class='{' '.join(classi_box)}'>"
                        f"<div style='font-weight:800;font-size:0.95rem;color:#FFFFFF;'>{giorno_num}{badge_oggi}</div>"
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
                    st.write(str(row.get("Riflessioni & Note", "")))
