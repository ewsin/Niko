import random
import uuid
from google import genai
from google.genai import types
from groq import Groq
import streamlit as st

st.set_page_config(page_title="Niko:ALLSTAR", page_icon="🦄", layout="wide")


@st.cache_resource
def get_clients():
    gem = genai.Client(api_key=st.secrets["API_KEY"], http_options={"timeout": 4.0})
    grq = Groq(api_key=st.secrets["GROQ_API_KEY"], timeout=4.0)
    return gem, grq


GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
PREFERRED_GROQ_MODELS = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]


def build_groq_model_list(client: Groq) -> list[str]:
    models = list(PREFERRED_GROQ_MODELS)
    try:
        for item in getattr(client.models.list(), "data", []) or []:
            mid = getattr(item, "id", "")
            if mid and mid not in models:
                if not any(b in mid.lower() for b in ["whisper", "guard", "tts", "embed", "safeguard"]):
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

EFEKT_SECENEKLERI = ["Sade", "Yildiz", "Kar", "Meteor", "Emoji"]
EFEKT_ETIKETLERI = {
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
    items = []
    if kod == "Meteor":
        for _ in range(14):
            l, d, s, h = rng.uniform(10, 110), rng.uniform(-6, 0), rng.uniform(1.8, 3.8), rng.uniform(65, 120)
            items.append(f"<span class='meteor-item' style='left:{l:.1f}%;height:{h:.0f}px;animation-duration:{s:.1f}s;animation-delay:{d:.1f}s;'></span>")
    else:
        harita = {
            "Yildiz": (["⭐", "✨", "🌟"], 18, 4.5, 8.5, 14, 24, "rain-item"),
            "Kar": (["❄️", "❅", "❆"], 22, 6.0, 11.0, 12, 22, "rain-item snow-item"),
            "Emoji": (["🦄", "🌸", "🎀", "💖", "🤖", "⚡"], 18, 4.0, 8.0, 18, 26, "rain-item"),
        }
        syms, adet, s1, s2, b1, b2, cls = harita[kod]
        for _ in range(adet):
            l, d, s, b = rng.uniform(2, 96), rng.uniform(-9, 0), rng.uniform(s1, s2), rng.uniform(b1, b2)
            items.append(f"<span class='{cls}' style='left:{l:.1f}%;font-size:{b:.0f}px;animation-duration:{s:.1f}s;animation-delay:{d:.1f}s;'>{rng.choice(syms)}</span>")
    return f"<div class='effect-layer'>{''.join(items)}</div>"


# --- SOL PANEL ---
with st.sidebar:
    st.markdown("### 🦄 Niko:ALLSTAR")
    if st.button("➕ Yeni Sohbet", use_container_width=True, type="primary"):
        yeni_sohbet()
        st.rerun()

    st.markdown("---")
    st.markdown("#### 💬 Son Sorduğum Sorular")
    for cid in list(st.session_state.chats.keys())[::-1]:
        aktif = cid == st.session_state.active_id
        baslik = st.session_state.chats[cid]["title"]
        c1, c2 = st.columns([0.80, 0.20])
        with c1:
            if st.button(f"{'🌸 ' if aktif else '💬 '}{baslik}", key=f"sel_{cid}", use_container_width=True, type="primary" if aktif else "secondary"):
                st.session_state.active_id = cid
                st.rerun()
        with c2:
            if st.button("🗑️", key=f"del_{cid}", use_container_width=True):
                del st.session_state.chats[cid]
                if not st.session_state.chats:
                    yeni_sohbet()
                elif st.session_state.active_id == cid:
                    st.session_state.active_id = list(st.
