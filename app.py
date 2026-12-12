import calendar
from datetime import date, datetime
import json
import urllib.request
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
    "<style>"
    ".stApp { background-color: #060913; color: #F8FAFC; }"
    ".block-container { padding-top: 1.3rem; padding-bottom: 2.5rem; }"
    "h1, h2, h3, h4 { color: #FFFFFF !important; }"
    "p, li, span, label, .stMarkdown, .stCaption { color: #E2E8F0; }"
    ".hero-banner { background: linear-gradient(125deg, #0F172A 0%, #162447 55%, #1E1B4B 100%); border: 1px solid #38BDF8; border-radius: 18px; padding: 1.35rem 1.65rem; margin-bottom: 1.25rem; }"
    ".hero-badge { display: inline-block; font-size: 0.75rem; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: #06281E; background-color: #34D399; padding: 4px 12px; border-radius: 999px; margin-bottom: 0.55rem; }"
    ".hero-title { font-size: 1.85rem; font-weight: 800; color: #FFFFFF; margin: 0; line-height: 1.2; }"
    ".hero-sub { font-size: 0.95rem; color: #CBD5E1; margin-top: 0.35rem; }"
    ".stTabs [data-baseweb='tab-list'] { gap: 0.5rem; background-color: #0F172A; padding: 0.45rem; border-radius: 14px; border: 1px solid #334155; }"
    ".stTabs [data-baseweb='tab'] { border-radius: 10px; padding: 0.55rem 1rem; font-weight: 700; color: #CBD5E1 !important; background-color: #1E293B; }"
    ".stTabs [aria-selected='true'] { background: linear-gradient(135deg, #10B981 0%, #0284C7 100%) !important; color: #FFFFFF !important; border: 1px solid #BAE6FD !important; }"
    "div[data-baseweb='input'] > div, div[data-baseweb='select'] > div, textarea { background-color: #111827 !important; color: #FFFFFF !important; border: 1px solid #475569 !important; border-radius: 10px !important; }"
    ".stButton > button[kind='primary'], .stFormSubmitButton > button[kind='primary'] { background: linear-gradient(135deg, #10B981 0%, #0EA5E9 100%); color: #FFFFFF !important; border: 1px solid #BAE6FD; font-weight: 800; border-radius: 11px; }"
    ".cal-day-box { background-color: #111827; border: 1px solid #334155; border-radius: 12px; padding: 0.5rem 0.6rem; min-height: 64px; margin-bottom: 0.25rem; }"
    ".cal-day-today { border: 2px solid #38BDF8; background-color: #0C2D48; }"
    ".cal-day-has-entry { background-color: #062E22; border: 1.5px solid #34D399; }"
    ".cal-day-selected { border: 2px solid #FBBF24; background-color: #2E2106; }"
    "</style>",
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

COINGECKO_IDS = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "SOL": "solana",
    "XRP": "ripple",
    "ADA": "cardano",
}


def get_gemini_client():
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def chiedi_gemini(prompt: str) -> str:
    client = get_gemini_client()
    if client is None:
        return ""
    try:
        res = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return (res.text or "").strip()
    except Exception:
        return ""


def normalizza_simbolo_tv(simbolo: str) -> str:
    s = (simbolo or "").strip().upper()
    if not s:
        return "BINANCE:BTCUSDT"
    s = s.split("(")[0].split("~")[0].split("@")[0].strip()
    mappa_rapida = {
        "BTC/USD": "BINANCE:BTCUSDT",
        "BTCUSD": "BINANCE:BTCUSDT",
        "BTCUSDT": "BINANCE:BTCUSDT",
        "XAU/USD": "OANDA:XAUUSD",
        "XAUUSD": "OANDA:XAUUSD",
        "GBP/CHF": "FX:GBPCHF",
        "GBPCHF": "FX:GBPCHF",
        "EUR/USD": "FX:EURUSD",
        "EURUSD": "FX:EURUSD",
        "USD/JPY": "FX:USDJPY",
        "USDJPY": "FX:USDJPY",
        "ETH/USD": "BINANCE:ETHUSDT",
        "ETHUSD": "BINANCE:ETHUSDT",
    }
    if s in mappa_rapida:
        return mappa_rapida[s]
    if ":" not in s:
        s_clean = s.replace("/", "").replace("-", "").replace(" ", "")
        if s_clean.endswith("USD") and len(s_clean) == 6 and s_clean[:3] in {"BTC", "ETH", "SOL", "XRP", "ADA"}:
            return f"BINANCE:{s_clean[:3]}USDT"
        if s_clean in {"BTC", "ETH", "SOL", "XRP"}:
            return f"BINANCE:{s_clean}USDT"
        if "XAU" in s_clean or "XAG" in s_clean:
            return f"OANDA:{s_clean}"
        if len(s_clean) == 6 and s_clean.isalpha():
            return f"FX:{s_clean}"
    return s


def _fetch_json(url: str) -> dict | None:
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


@st.cache_data(ttl=0)
def leggi_prezzo_istantaneo(tv_symbol: str) -> tuple[float | None, str]:
    """Recupera il prezzo reale al momento del click da piu' fonti pubbliche."""
    sym = tv_symbol.upper()
    if sym.startswith("BINANCE:") and sym.endswith("USDT"):
        pair = sym.replace("BINANCE:", "")
        base_coin = pair.replace("USDT", "")

        d1 = _fetch_json(f"https://data-api.binance.vision/api/v3/ticker/price?symbol={pair}")
        if d1 and "price" in d1 and float(d1["price"]) > 0:
            return float(d1["price"]), f"Binance Vision ({pair})"

        d2 = _fetch_json(f"https://api.binance.com/api/v3/ticker/price?symbol={pair}")
        if d2 and "price" in d2 and float(d2["price"]) > 0:
            return float(d2["price"]), f"Binance API ({pair})"

        cg_id = COINGECKO_IDS.get(base_coin)
        if cg_id:
            d3 = _fetch_json(f"https://api.coingecko.com/api/v3/simple/price?ids={cg_id}&vs_currencies=usd")
            if d3 and cg_id in d3 and "usd" in d3[cg_id] and float(d3[cg_id]["usd"]) > 0:
                return float(d3[cg_id]["usd"]), f"CoinGecko USD ({base_coin})"

    return None, "Nessun feed live raggiungibile"


def calcola_livelli_setup(prezzo: float, direzione: str, stile: str, tf: str) -> tuple[float, float, float, str]:
    """Calcola Entry, SL e TP in modo deterministico e coerente col prezzo reale."""
    tf_mult = {
        "M1": 0.65,
        "M5": 1.0,
        "M15": 1.45,
        "M30": 2.0,
        "H1": 2.8,
        "H4": 4.2,
        "D1": 6.5,
    }.get(tf, 1.0)

    stile_mult = {
        "Intraday / Scalping": 0.85,
        "Swing / Intraday": 1.35,
        "Breakout & Pullback": 1.15,
    }.get(stile, 1.0)

    # Rischio percentuale calibrato in base a TF e stile operativo
    risk_pct = 0.0022 * tf_mult * stile_mult
    risk_pct = max(0.0012, min(risk_pct, 0.035))
    rr_ratio = 2.0
    reward_pct = risk_pct * rr_ratio

    if prezzo >= 100:
        dec = 2
    elif prezzo >= 1:
        dec = 4
    else:
        dec = 6

    if direzione == "LONG":
        entry = round(prezzo * (1 - risk_pct * 0.25), dec)
        sl = round(entry * (1 - risk_pct), dec)
        tp = round(entry * (1 + reward_pct), dec)
    else:
        entry = round(prezzo * (1 + risk_pct * 0.25), dec)
        sl = round(entry * (1 + risk_pct), dec)
        tp = round(entry * (1 - reward_pct), dec)

    return entry, sl, tp, f"1:{rr_ratio:.1f}"


def mostra_tick_websocket(tv_symbol: str):
    """Mostra il prezzo che scorre al secondo nel browser via WebSocket per le coppie crypto Binance."""
    sym = tv_symbol.upper()
    if sym.startswith("BINANCE:") and sym.endswith("USDT"):
        ws_pair = sym.replace("BINANCE:", "").lower()
        html_ws = (
            f'<div style="display:flex;align-items:center;justify-content:space-between;'
            f'background:#0F172A;border:1px solid #334155;border-radius:10px;padding:0.5rem 0.85rem;margin-bottom:0.5rem;">'
            f'<span style="font-weight:700;color:#38BDF8;">⚡ Tick Live al Secondo ({ws_pair.upper()})</span>'
            f'<span id="live_price_val" style="font-weight:800;color:#34D399;font-size:1.05rem;">Connessione...</span>'
            f'<span id="live_price_time" style="font-size:0.8rem;color:#94A3B8;">--:--:--</span>'
            f"</div>"
            f"<script>"
            f"const ws = new WebSocket('wss://stream.binance.com:9443/ws/{ws_pair}@trade');"
            f"ws.onmessage = (ev) => {{"
            f"  const d = JSON.parse(ev.data);"
            f"  if (d && d.p) {{"
            f"    document.getElementById('live_price_val').innerText = parseFloat(d.p).toLocaleString('en-US', {{minimumFractionDigits: 2, maximumFractionDigits: 5}});"
            f"    document.getElementById('live_price_time').innerText = new Date(d.T || Date.now()).toLocaleTimeString('it-IT');"
            f"  }}"
            f"}};"
            f"</script>"
        )
        components.html(html_ws, height=52)
    else:
        st.caption(f"📈 Stream tick automatico su coppie crypto Binance; per `{sym}` il riferimento è il grafico TradingView live.")


def mostra_grafico_tradingview(simbolo: str, tf: str = "M15", altezza: int = 440):
    tv_symbol = normalizza_simbolo_tv(simbolo)
    interval = TF_TO_TV_INTERVAL.get(tf, "15")

    widget_cfg = {
        "autosize": True,
        "symbol": tv_symbol,
        "interval": interval,
        "timezone": "Europe/Rome",
        "theme": "dark",
        "style": "1",
        "locale": "it",
        "allow_symbol_change": True,
        "calendar": False,
        "support_host": "https://www.tradingview.com",
    }
    cfg_json = json.dumps(widget_cfg)

    html_code = (
        f'<div style="height:{altezza}px;width:100%;border-radius:14px;overflow:hidden;border:1px solid #334155;background:#0F172A;">'
        '<div class="tradingview-widget-container" style="height:100%;width:100%;">'
        '<div class="tradingview-widget-container__widget" style="height:100%;width:100%;"></div>'
        '<script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>'
        f"{cfg_json}"
        "</script></div></div>"
    )
    components.html(html_code, height=altezza + 12)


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

st.markdown(
    '<div class="hero-banner">'
    '<div class="hero-badge">● Live Market Desk</div>'
    '<div class="hero-title">📡 Radar Trading AI</div>'
    '<div class="hero-sub">Analisi Idee • Setup AI Calibrati su Prezzo Reale • Supporto Chat AI • Trading Journal</div>'
    "</div>",
    unsafe_allow_html=True,
)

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
    st.caption("Scrivi l'asset e la tua idea operativa, imposta Entry, Stop Loss e Take Profit e ricevi una valutazione chiara.")

    c1, c2, c3 = st.columns([2, 1, 1])
    idea_asset = c1.text_input("Asset", placeholder="Es. XAU/USD, GBP/CHF, BTC/USD...", key="t1_asset")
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
                "Sei un assistente di analisi per il trading. Valuta in modo diretto, chiaro e pratico "
                "questa idea dell'utente:\n"
                f"- Asset: {asset_pulito}\n"
                f"- Direzione: {idea_dir}\n"
                f"- Timeframe: {idea_tf}\n"
                f"- Entry inserito: {idea_entry}\n"
                f"- Stop Loss inserito: {idea_sl}\n"
                f"- Take Profit inserito: {idea_tp}\n"
                f"- Idea: {idea_desc}\n\n"
                "Calcola anche il rapporto Rischio/Rendimento (R:R) se Entry, SL e TP sono diversi da 0 e coerenti "
                "con la direzione. Non inventare quotazioni esterne non fornite.\n\n"
                "Rispondi con quattro punti brevi e concreti:\n"
                "1. **Lettura dell'idea e coerenza dei livelli (Entry / SL / TP e R:R)**\n"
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
        "Se il sistema non ottiene un prezzo reale in tempo reale al momento del click, mostra **nessun setup consigliato**."
    )

    s1, s2, s3, s4 = st.columns([2, 1.1, 0.8, 0.9])
    setup_asset = s1.text_input(
        "Asset / Simbolo",
        value="BTC/USD",
        placeholder="Es. BTC/USD, ETH/USD, SOL/USD...",
        key="t2_asset",
    )
    setup_stile = s2.selectbox(
        "Stile operativo",
        ["Intraday / Scalping", "Swing / Intraday", "Breakout & Pullback"],
        key="t2_stile",
    )
    setup_tf = s3.selectbox(
        "Timeframe",
        ["M1", "M5", "M15", "M30", "H1", "H4", "D1"],
        index=1,
        key="t2_tf",
    )
    setup_dir = s4.selectbox(
        "Direzione",
        ["LONG", "SHORT"],
        key="t2_dir",
    )

    tv_simbolo_attivo = normalizza_simbolo_tv(setup_asset)
    mostra_tick_websocket(tv_simbolo_attivo)
    mostra_grafico_tradingview(simbolo=setup_asset, tf=setup_tf, altezza=430)

    if st.button("✨ Genera setup in tempo reale", type="primary", use_container_width=True):
        istante_click = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        prezzo_live, fonte_live = leggi_prezzo_istantaneo(tv_simbolo_attivo)

        if not setup_asset.strip() or prezzo_live is None or prezzo_live <= 0:
            st.session_state.setup_ai_out = "nessun setup consigliato"
        else:
            entry_val, sl_val, tp_val, rr_str = calcola_livelli_setup(
                prezzo=prezzo_live,
                direzione=setup_dir,
                stile=setup_stile,
                tf=setup_tf,
            )
            asset_target = setup_asset.strip()

            prompt_mot = (
                f"Scrivi solo una motivazione tecnica breve (massimo 2-3 righe in italiano) per un setup **{setup_dir}** "
                f"su **{asset_target}** (`{tv_simbolo_attivo}`) su timeframe **{setup_tf}** ({setup_stile}), "
                f"con prezzo live **{prezzo_live}** alle **{istante_click}**, Ingresso **{entry_val}**, "
                f"Stop Loss **{sl_val}**, Take Profit **{tp_val}** e R:R **{rr_str}**. "
                "Non inventare altri numeri di prezzo diversi da quelli indicati."
            )
            with st.spinner("Verifica prezzo live e preparazione setup..."):
                motivazione = chiedi_gemini(prompt_mot)
                if not motivazione:
                    motivazione = (
                        f"Setup {setup_dir} calibrato sul prezzo live di {prezzo_live} ({fonte_live}) "
                        f"con gestione del rischio su timeframe {setup_tf} e rapporto R:R {rr_str}."
                    )

            st.session_state.setup_ai_out = (
                f"- **Direzione e Timeframe:** {setup_dir} — {setup_tf} ({setup_stile})\n"
                f"- **Prezzo live rilevato ({istante_click} • {fonte_live}):** `{prezzo_live}`\n"
                f"- **Motivazione breve:** {motivazione}\n"
                f"- **Ingresso:** `{entry_val}`\n"
                f"- **Stop Loss:** `{sl_val}`\n"
                f"- **Take Profit:** `{tp_val}`\n"
                f"- **Rischio / Rendimento (R:R):** `{rr_str}`\n\n"
                "*Nota: spunto di analisi e studio, non consulenza finanziaria.*"
            )

    if st.session_state.setup_ai_out:
        with st.container(border=True):
            if st.session_state.setup_ai_out.strip().lower() == "nessun setup consigliato":
                st.markdown("### nessun setup consigliato")
            else:
                asset_mostrato = setup_asset.strip() or "Asset"
                st.markdown(f"### 🧭 Setup Consigliato in Tempo Reale — {asset_mostrato}")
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
            "Sei un assistente AI di supporto per il trading. Rispondi in italiano in modo chiaro, utile e diretto.\n"
            f"Data/ora attuale: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
            f"Ultima analisi idea utente: {st.session_state.analisi_idea_out or 'Nessuna'}\n"
            f"Ultimo setup AI: {st.session_state.setup_ai_out or 'Nessuno'}\n\n"
            f"Conversazione recente:\n{storia}\n\n"
            f"Domanda utente: {user_msg}"
        )

        with chat_area:
            with st.chat_message("assistant"):
                with st.spinner("Sto scrivendo..."):
                    reply = chiedi_gemini(prompt_c) or "Non sono riuscito a generare una risposta in questo momento."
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
    nav2.markdown(f"<h4 style='text-align:center;margin:0.2rem 0;color:#38BDF8;'>📅 {nome_mese} {st.session_state.cal_anno}</h4>", unsafe_allow_html=True)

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
        cols_hdr[idx_g].markdown(f"<div style='text-align:center;font-weight:800;color:#7DD3FC;'>{g_nome}</div>", unsafe_allow_html=True)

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

                    badge_oggi = " • OGGI" if is_today else ""
                    badge_voci = f"📝 {n_voci} {'voce' if n_voci == 1 else 'voci'}" if n_voci > 0 else "—"

                    st.markdown(
                        f"<div class='{' '.join(classi_box)}'>"
                        f"<div style='font-weight:800;font-size:0.95rem;color:#FFFFFF;'>{giorno_num}{badge_oggi}</div>"
                        f"<div style='font-size:0.78rem;color:#34D399;margin-top:0.25rem;'>{badge_voci}</div>"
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
