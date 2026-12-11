import random
import uuid
from google import genai
from google.genai import types
from groq import Groq
import streamlit as st

# 1. Sayfa ayarları (Her zaman ilk satırda olmalı)
st.set_page_config(page_title="Niko:ALLSTAR", page_icon="🦄", layout="wide")


# API istemcilerini önbelleğe al (Sayfa açılışını yavaşlatmaması için sadece gerekince çağrılır)
@st.cache_resource
def get_clients():
    gem = genai.Client(api_key=st.secrets["API_KEY"], http_options={"timeout": 4.0})
    grq = Groq(api_key=st.secrets["GROQ_API_KEY"], timeout=4.0)
    return gem, grq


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


# --- SOHBET YÖNETİMİ ---
def yeni_sohbet_olustur():
    yeni_id = str(uuid.uuid4())[:8]
    st.session_state.chats[yeni_id] = {
        "title": "Yeni Sohbet",
        "messages": [],
