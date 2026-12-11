import random
import uuid
from google import genai
from google.genai import types
from groq import Groq
import streamlit as st

st.set_page_config(page_title="Niko:ALLSTAR", page_icon="🦄", layout="wide")


@st.cache_resource
def get_clients():
    gem_key = st.secrets["API_KEY"].strip()
    grq_key = st.secrets["GROQ_API_KEY"].strip()
    gem = genai.Client(api_key=gem_key, http_options={"timeout": 6.0})
    grq = Groq(api_key=grq_key, timeout=15.0)
    return gem, grq


GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
PREFERRED_GROQ_MODELS = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]


def build_groq_model_list(client: Groq) -> list[str]:
    models = list(PREFERRED_GROQ_MODELS)
    try:
        resp = client.models.list()
        for item in getattr(resp, "data", []) or []:
            mid = getattr(item, "id", "")
            if mid and mid not in models:
                low = mid.lower()
                if not any(b in low for b in ["whisper", "guard", "tts", "embed", "safeguard"]):
                    models.append(mid)
    except Exception:
        pass
    return models


sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino öğreten hızlı, esprili ve atik bir atölye asistanısın.
KİMLİK VE KURALLAR:
- Kullanıcıya "patron" de.
- Çok düşünme, lafı uzatma; net, esprili ve hızlı cevap ver.
- Tam çalışan proje kodu (setup ve loop blokları) verme; mantığı öğret, kısa komut taslağı göster.
- Noktalı virgül (;), süslü parantez ({}) ve büyük/küçük harf hatalarına dikkat çek.
- "sistem", "hangi sistem", "hangi model" veya "nereden alıyorsun" denirse hangi sağlayıcı ve modelden yanıt verdiğini açıkça söyle."""


def yeni_sohbet():
    cid = str(uuid.uuid4())[:8]
    st.session_state.chats[cid] = {"title": "Yeni Sohbet", "messages": []}
    st.session_state.active_id = cid


if "chats" not in st.session_state:
    st.session_state.chats = {}
    yeni_sohbet()

if "active_id" not in st.session_state or st.session_state.active_id not in st.session_state.chats:
    st.session_state.active_id = list(st.session_state.chats.keys())[-1]

if "bg_effect" not in st.session_state:
    st.session_state.bg_effect = "Sade"

EFEKTLER = {
    "Sade": "Sade (Efektsiz)",
    "Yildiz": "⭐ Yıldız Yağmuru",
    "Kar": "❄️ Kar Yağışı",
    "Meteor": "☄️ Meteor Yağmuru",
    "Emoji": "🦄 Emoji Yağmuru",
}


@st.cache_data
def efekt_html_uret(kod: str) -> str:
    if kod == "Sade":
        return ""
    rng = random.Random(42)
