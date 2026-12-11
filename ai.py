import random
import uuid
from google import genai
from google.genai import types
from groq import Groq
import streamlit as st

# Sayfa tasarımı (Gemini benzeri geniş ve ferah yerleşim)
st.set_page_config(page_title="Niko:ALLSTAR", page_icon="🦄", layout="wide")


@st.cache_resource
def get_clients():
    gem = genai.Client(api_key=st.secrets["API_KEY"], http_options={"timeout": 4.0})
    grq = Groq(api_key=st.secrets["GROQ_API_KEY"], timeout=4.0)
    return gem, grq


gemini_client, groq_client = get_clients()

# Model Tanımları
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
PREFERRED_GROQ_MODELS = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]


def build_groq_model_list(client: Groq) -> list[str]:
    models_to_try = list(PREFERRED_GROQ_MODELS)
    try:
        resp = client.models.list()
        data = getattr(resp, "data", None)
        if data:
            for item in data:
                mid = getattr(item, "id", "")
                if isinstance(mid, str) and mid:
                    low = mid.lower()
                    if not any(bad in low for bad in ["whisper", "guard", "tts", "embed", "safeguard"]):
                        if mid not in models_to_try:
                            models_to_try.append(mid)
    except Exception:
        pass
    return models_to_try


# Hızlı ve atik sistem komutu
sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino öğreten hızlı, esprili ve atik bir atölye asistanısın.

KİMLİK VE KURALLAR:
- Kullanıcıya "patron" de.
- Çok düşünme, lafı uzatma; net, esprili ve hızlı cevap ver.
- Tam çalışan proje kodu (setup ve loop blokları) verme; mantığı öğret, kısa komut taslağı göster.
- Noktalı virgül (;), süslü parantez ({}) ve büyük/küçük harf hatalarına dikkat çek.
- "sistem", "hangi sistem", "hangi model" veya "nereden alıyorsun" denirse hangi sağlayıcı ve modelden yanıt verdiğini açıkça söyle."""


# --- SOHBET YÖNETİMİ (SESSION STATE) ---
def yeni_sohbet_olustur():
    yeni_id = str(uuid.uuid4())[:8]
    st.session_state.chats[yeni_id] = {
        "title": "Yeni Sohbet",
        "messages": [],
    }
    st.session_state.active_chat_id = yeni_id


if "chats" not in st.session_state:
    st.session_state.chats = {}
    yeni_sohbet_olustur()

if "active_chat_id" not in st.session_state or st.session_state.active_chat_id not in st.session_state.chats:
    if st.session_state.chats:
        st.session_state.active_chat_id = list(st.session_state.chats.keys())[-1]
    else:
        yeni_sohbet_olustur()

if "bg_effect" not in st.session_state:
    st.session_state.bg_effect = "Sade (Efektsiz)"


# --- YAĞMUR GİBİ AKAN ARKA PLAN EFEKTİ ÜRETİCİ ---
def arka_plan_efekti_html(efekt_adi: str) -> str:
    if efekt_adi == "Sade (Efektsiz)":
        return ""

    rng = random.Random(42)  # Sayfa yenilense de akış düzeni bozulmasın
    parcaciklar = []

    if efekt_adi == "⭐ Yıldız Yağmuru":
        semboller = ["⭐", "✨", "🌟", "✦"]
        for _ in range(32):
            left = rng.uniform(0, 98)
            delay = rng.uniform(-10, 0)
            dur = rng.uniform(4.5, 9.5)
            size = rng.uniform(14, 26)
            sym = rng.choice(semboller)
            parcaciklar.append
