Python
import re
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Radar Trading AI",
    page_icon="📡",
    layout="wide",
)

SHEET_SHARE_URL = "https://docs.google.com/spreadsheets/d/1F3AbbkULRjnis4se_tzlmq4w1FecG6JKQOOvACR89CQ/edit?usp=sharing"


def costruisci_url_csv(share_url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", share_url)
    if not match:
        return share_url
    sheet_id = match.group(1)
    gid_match = re.search(r"[#&?]gid=([0-9]+)", share_url)
    gid = gid_match.group(1) if gid_match else "0"
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"


@st.cache_data(ttl=20)
def carica_segnali(share_url: str) -> pd.DataFrame:
    csv_url = costruisci_url_csv(share_url)
    df = pd.read_csv(csv_url)
    df = df.dropna(how="all")
    return df


st.title("📡 Radar Trading AI — Dashboard")
st.caption("Monitoraggio segnali con Analista e Risk Manager (human-in-the-loop)")

col_top1, col_top2 = st.columns([1, 4])
with col_top1:
    if st.button("🔄 Aggiorna dati", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

if "INCOLLA_QUI_IL_LINK_DEL_FOGLIO" in SHEET_SHARE_URL or not SHEET_SHARE_URL.strip():
    st.warning("Inserisci prima il link del tuo foglio Google `Radar_Trading_AI` nella variabile `SHEET_SHARE_URL` dentro `app.py`.")
    st.stop()

try:
    df = carica_segnali(SHEET_SHARE_URL)
except Exception as e:
    st.error(f"Impossibile leggere il foglio Google. Controlla che sia condiviso come 'Chiunque abbia il link -> Visualizzatore'. Dettaglio: {e}")
    st.stop()

if df.empty:
    st.info("Nessun segnale presente al momento nel foglio `Radar_Trading_AI`.")
    st.stop()

totale = len(df)
col_analisi = "Analisi Agenti" if "Analisi Agenti" in df.columns else None
analizzati = int(df[col_analisi].notna().sum()) if col_analisi else 0
approvati = (
    int(df[col_analisi].astype(str).str.contains("APPROVATO", case=False, na=False).sum())
    if col_analisi
    else 0
)

m1, m2, m3 = st.columns(3)
m1.metric("Segnali totali", totale)
m2.metric("Analizzati dall'AI", analizzati)
m3.metric("Segnali APPROVATI", approvati)

st.divider()

filtro_esito = st.selectbox(
    "Filtra per esito Risk Manager",
    ["Tutti", "APPROVATO", "SCARTATO", "In attesa di analisi"],
)

df_filtrato = df.copy()
if col_analisi and filtro_esito != "Tutti":
    serie_testo = df_filtrato[col_analisi].astype(str)
    if filtro_esito == "APPROVATO":
        df_filtrato = df_filtrato[serie_testo.str.contains("APPROVATO", case=False, na=False)]
    elif filtro_esito == "SCARTATO":
        df_filtrato = df_filtrato[serie_testo.str.contains("SCARTATO", case=False, na=False)]
    elif filtro_esito == "In attesa di analisi":
        df_filtrato = df_filtrato[
            df_filtrato[col_analisi].isna() | (serie_testo.str.strip() == "")
        ]

st.dataframe(df_filtrato, use_container_width=True, hide_index=True)

st.subheader("Dettaglio segnali e analisi agenti")
for idx, row in df_filtrato.iloc[::-1].iterrows():
    risorsa = row.get("Risorsa", f"Segnale #{idx + 1}")
    data_ora = row.get("Data/Ora", "")
    stato = row.get("Stato", "")
    titolo_card = f"{risorsa} — {data_ora}" if data_ora else str(risorsa)
    if stato:
        titolo_card += f" [{stato}]"

    with st.expander(titolo_card, expanded=False):
        c1, c2, c3 = st.columns(3)
        c1.write(f"**Direzione:** {row.get('Direzione', '-')}")
        c2.write(f"**Stato:** {row.get('Stato', '-')}")
        c3.write(f"**Prezzo / SL / TP:** {row.get('Prezzo / SL / TP', '-')}")

        analisi_txt = str(row.get("Analisi Agenti", "") or "").strip()
        if analisi_txt:
            st.markdown(analisi_txt.replace("\n", "  \n"))
        else:
            st.info("Analisi AI non ancora completata per questa riga.")
