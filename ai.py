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
PREFERRED_GROQ = [
    "llama-3.1-8b-instant",
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen/qwen3-32b",
]
BAD_GROQ_KEYWORDS = ["whisper", "guard", "tts", "embed", "safeguard", "playai", "orpheus"]


def get_active_groq_models(client: Groq) -> list[str]:
    try:
        resp = client.models.list()
        live_models = []
        for item in getattr(resp, "data", []) or []:
            mid = getattr(item, "id", "")
            if mid and not any(b in mid.lower() for b in BAD_GROQ_KEYWORDS):
                live_models.append(mid)
        if live_models:
            ordered = [m for m in PREFERRED_GROQ if m in live_models]
            others = [m for m in live_models if m not in ordered]
            return ordered + others
    except Exception:
        pass
    return list(PREFERRED_GROQ)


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
    items = []
    if kod == "Meteor":
        for _ in range(14):
            l = rng.uniform(10, 110)
            d = rng.uniform(-6, 0)
            s = rng.uniform(1.8, 3.8)
            h = rng.uniform(65, 120)
            items.append(
                f"<span class='meteor-item' style='left:{l:.1f}%;height:{h:.0f}px;"
                f"animation-duration:{s:.1f}s;animation-delay:{d:.1f}s;'></span>"
            )
    else:
        ayar = {
            "Yildiz": (["⭐", "✨", "🌟"], 18, 4.5, 8.5, 14, 24, "rain-item"),
            "Kar": (["❄️", "❅", "❆"], 22, 6.0, 11.0, 12, 22, "rain-item snow-item"),
            "Emoji": (["🦄", "🌸", "🎀", "💖", "🤖", "⚡"], 18, 4.0, 8.0, 18, 26, "rain-item"),
        }
        syms, adet, s1, s2, b1, b2, cls = ayar[kod]
        for _ in range(adet):
            l = rng.uniform(2, 96)
            d = rng.uniform(-9, 0)
            s = rng.uniform(s1, s2)
            b = rng.uniform(b1, b2)
            sym = rng.choice(syms)
            items.append(
                f"<span class='{cls}' style='left:{l:.1f}%;font-size:{b:.0f}px;"
                f"animation-duration:{s:.1f}s;animation-delay:{d:.1f}s;'>{sym}</span>"
            )
    return f"<div class='effect-layer'>{''.join(items)}</div>"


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
            ikon = "🌸 " if aktif else "💬 "
            tip = "primary" if aktif else "secondary"
            if st.button(f"{ikon}{baslik}", key=f"sel_{cid}", use_container_width=True, type=tip):
                st.session_state.active_id = cid
                st.rerun()
        with c2:
            if st.button("🗑️", key=f"del_{cid}", use_container_width=True):
                del st.session_state.chats[cid]
                if not st.session_state.chats:
                    yeni_sohbet()
                elif st.session_state.active_id == cid:
                    kalanlar = list(st.session_state.chats.keys())
                    st.session_state.active_id = kalanlar[-1]
                st.rerun()

    st.markdown("---")
    st.markdown("#### 🎨 Arka Plan")
    secenekler = list(EFEKTLER.keys())
    st.session_state.bg_effect = st.radio(
        "Arka Plan",
        options=secenekler,
        format_func=lambda x: EFEKTLER[x],
        index=secenekler.index(st.session_state.bg_effect),
        label_visibility="collapsed",
    )


st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(135deg, #FFFFFF 0%, #FFE4EE 45%, #FFB6D2 100%); background-attachment: fixed; color: #4A152C; }
    .main .block-container { max-width: 860px; padding-top: 2rem; }
    header[data-testid="stHeader"] { background-color: transparent !important; }
    section[data-testid="stSidebar"] { background: rgba(255, 245, 249, 0.88) !important; border-right: 1.5px solid rgba(255,255,255,0.9) !important; }
    section[data-testid="stSidebar"] .stButton button { border-radius: 14px !important; font-weight: 600 !important; text-align: left !important; }
    h1 { color: #B81D5B !important; text-shadow: 0 2px 10px rgba(255,255,255,0.9); font-weight: 800 !important; }
    [data-testid="stChatMessage"] { background: rgba(255,255,255,0.72) !important; border: 1.5px solid rgba(255,255,255,0.95) !important; border-radius: 22px !important; padding: 14px 18px !important; margin-bottom: 12px !important; box-shadow: 0 6px 20px rgba(214,51,132,0.10) !important; }
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color: #4A152C !important; font-size: 1.02rem; }
    [data-testid="stBottom"] > div { background: transparent !important; }
    [data-testid="stChatInput"] { background: rgba(255,255,255,0.88) !important; border: 2px solid rgba(255,255,255,0.95) !important; border-radius: 26px !important; box-shadow: 0 6px 22px rgba(232,62,140,0.16) !important; }
    [data-testid="stChatInput"] textarea { color: #4A152C !important; font-weight: 500 !important; }
    [data-testid="stChatInput"] textarea::placeholder { color: #B05A7E !important; }
    [data-testid="stChatInput"] button { color: #D63384 !important; }
    [data-testid="stSpinner"] > div { background: rgba(255,255,255,0.85); border: 1.5px solid rgba(255,255,255,0.95); padding: 8px 16px; border-radius: 18px; color: #B81D5B !important; font-weight: 600; display: inline-flex; align-items: center; }
    .model-badge { font-size: 0.78rem; color: #A61952; background: rgba
