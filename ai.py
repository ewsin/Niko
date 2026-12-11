import base64
import random
import urllib.parse
import uuid
from google import genai
from google.genai import types
from groq import Groq
import requests
import streamlit as st

st.set_page_config(page_title="Niko:ALLSTAR", page_icon="🦄", layout="wide")


@st.cache_resource
def get_clients():
    gem_key = st.secrets["API_KEY"].strip()
    grq_key = st.secrets["GROQ_API_KEY"].strip()
    gem = genai.Client(api_key=gem_key)
    grq = Groq(api_key=grq_key, timeout=15.0)
    return gem, grq


NANO_BANANA_MODELS = [
    "gemini-2.5-flash-image",
    "gemini-3-pro-image-preview",
]

PREFERRED_GEMINI = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
]
BAD_GEMINI_KEYWORDS = ["embed", "imagen", "image", "veo", "tts", "audio", "live", "aqa"]

PREFERRED_GROQ = [
    "llama-3.1-8b-instant",
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen/qwen3-32b",
]
BAD_GROQ_KEYWORDS = ["whisper", "guard", "tts", "embed", "safeguard", "playai", "orpheus"]


def get_active_gemini_models(client) -> list[str]:
    try:
        live = []
        for item in client.models.list():
            name = getattr(item, "name", "").replace("models/", "")
            low = name.lower()
            if "gemini" in low and not any(b in low for b in BAD_GEMINI_KEYWORDS):
                live.append(name)
        if live:
            ordered = [m for m in PREFERRED_GEMINI if m in live]
            flashes = [m for m in live if "flash" in m.lower() and m not in ordered]
            return ordered + flashes[:3]
    except Exception:
        pass
    return list(PREFERRED_GEMINI)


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


def gemini_hata_ozeti(hata: str) -> str:
    low = hata.lower()
    if "429" in low or "quota" in low or "resource_exhausted" in low:
        return "429 (Kota doldu)"
    if "404" in low or "not_found" in low:
        return "404 (Model bulunamadı)"
    if "401" in low or "403" in low or "api_key" in low or "permission" in low:
        return "API Anahtarı yetkisiz"
    return hata[:60]


def fotograf_promptu_hazirla(client, ham_istek: str) -> str:
    cevirilmis = ham_istek
    try:
        for gm in get_active_gemini_models(client)[:1]:
            res = client.models.generate_content(
                model=gm,
                contents=(
                    "Translate and expand this request into a detailed English real-life DSLR camera photograph "
                    "prompt (max 40 words). Describe lighting, real textures, and natural environment. "
                    "Return ONLY the English prompt, no quotes: "
                    f"{ham_istek}"
                ),
            )
            if res and res.text:
                cevirilmis = res.text.strip()
                break
    except Exception:
        pass

    return (
        f"Authentic real-life candid photograph of {cevirilmis}. "
        "Shot on a 35mm DSLR camera, natural lighting, real physical materials, realistic shadows, "
        "sharp focus, unedited documentary photography. "
        "Strictly NO illustration, NO drawing, NO cartoon, NO anime, NO 3D render, NO CGI."
    )


def nano_banana_fotograf_uret(client, prompt_metni: str):
    hatalar = []
    for nb_model in NANO_BANANA_MODELS:
        try:
            res = client.models.generate_content(
                model=nb_model,
                contents=prompt_metni,
                config=types.GenerateContentConfig(
                    response_modalities=["TEXT", "IMAGE"],
                ),
            )
            for cand in getattr(res, "candidates", []) or []:
                content = getattr(cand, "content", None)
                for part in getattr(content, "parts", []) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        raw = inline.data
                        img_data = base64.b64decode(raw) if isinstance(raw, str) else raw
                        if img_data:
                            return img_data, f"Nano Banana ({nb_model})", hatalar
        except Exception as err:
            hatalar.append(f"{nb_model}: {gemini_hata_ozeti(str(err))}")
    return None, "", hatalar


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

if "image_mode" not in st.session_state:
    st.session_state.image_mode = False

EFEKTLER = {
    "Sade": "🌸 Sade (Pembe Atölye)",
    "Yildiz": "⭐ Yıldız Yağmuru (Gece Göğü)",
    "Kar": "❄️ Kar Yağışı (Kış Akşamı)",
    "Meteor": "☄️ Meteor Yağmuru (Uzay)",
    "Emoji": "🦄 Emoji Yağmuru (Gökkuşağı)",
}


@st.cache_data
def efekt_html_uret(kod: str) -> str:
    if kod == "Sade":
        return ""
    rng = random.Random(42)
    items = []
    if kod == "Meteor":
        for _ in range(16):
            l = rng.uniform(10, 110)
            d = rng.uniform(-6, 0)
            s = rng.uniform(1.6, 3.5)
            h = rng.uniform(75, 140)
            items.append(
                f"<span class='meteor-item' style='left:{l:.1f}%;height:{h:.0f}px;"
                f"animation-duration:{s:.1f}s;animation-delay:{d:.1f}s;'></span>"
            )
    else:
        ayar = {
            "Yildiz": (["⭐", "✨", "🌟", "💫"], 22, 4.5, 8.5, 14, 24, "rain-item star-item"),
            "Kar": (["❄️", "❅", "❆", "•"], 26, 5.5, 10.5, 13, 24, "rain-item snow-item"),
            "Emoji": (["🦄", "🌸", "🎀", "💖", "🤖", "⚡"], 20, 4.0, 8.0, 18, 26, "rain-item"),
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


@st.cache_data
def tema_css_uret(kod: str) -> str:
    temalar = {
        "Sade": {
            "bg": "linear-gradient(135deg, #FFFFFF 0%, #FFE4EE 45%, #FFB6D2 100%)",
            "sidebar": "rgba(255, 245, 249, 0.90)",
            "sidebar_border": "rgba(255, 255, 255, 0.95)",
            "text": "#4A152C",
            "title": "#B81D5B",
            "title_glow": "rgba(255, 255, 255, 0.9)",
            "msg_bg": "rgba(255, 255, 255, 0.76)",
            "msg_border": "rgba(255, 255, 255, 0.95)",
            "input_bg": "rgba(255, 255, 255, 0.90)",
            "placeholder": "#B05A7E",
            "accent": "#D63384",
            "badge_bg": "rgba(255, 255, 255, 0.92)",
            "badge_text": "#A61952",
            "badge_border": "rgba(255, 182, 210, 0.85)",
            "note_bg": "rgba(255, 240, 245, 0.90)",
            "note_text": "#7A2E4D",
        },
        "Yildiz": {
            "bg": "radial-gradient(circle at top, #1E2952 0%, #0F1633 52%, #070A1A 100%)",
            "sidebar": "rgba(11, 16, 38, 0.88)",
            "sidebar_border": "rgba(148, 163, 184, 0.25)",
            "text": "#F1F5F9",
            "title": "#FDE047",
            "title_glow": "rgba(253, 224, 71, 0.35)",
            "msg_bg": "rgba(15, 23, 42, 0.72)",
            "msg_border": "rgba(253, 224, 71, 0.28)",
            "input_bg": "rgba(15, 23, 42, 0.86)",
            "placeholder": "#94A3B8",
            "accent": "#FACC15",
            "badge_bg": "rgba(30, 41, 59, 0.92)",
            "badge_text": "#FDE047",
            "badge_border": "rgba(253, 224, 71, 0.35)",
            "note_bg": "rgba(30, 41, 59, 0.85)",
            "note_text": "#CBD5E1",
        },
        "Kar": {
            "bg": "linear-gradient(160deg, #16283E 0%, #2B4C73 50%, #567EA6 100%)",
            "sidebar": "rgba(18, 34, 54, 0.88)",
            "sidebar_border": "rgba(186, 230, 253, 0.28)",
            "text": "#F0F9FF",
            "title": "#BAE6FD",
            "title_glow": "rgba(186, 230, 253, 0.45)",
            "msg_bg": "rgba(15, 30, 48, 0.70)",
            "msg_border": "rgba(186, 230, 253, 0.32)",
            "input_bg": "rgba(15, 30, 48, 0.86)",
            "placeholder": "#93C5FD",
            "accent": "#38BDF8",
            "badge_bg": "rgba(23, 45, 70, 0.92)",
            "badge_text": "#BAE6FD",
            "badge_border": "rgba(125, 211, 252, 0.4)",
            "note_bg": "rgba(23, 45, 70, 0.85)",
            "note_text": "#E0F2FE",
        },
        "Meteor": {
            "bg": "radial-gradient(circle at 80% 15%, #3B124A 0%, #170926 48%, #06040D 100%)",
            "sidebar": "rgba(14, 7, 26, 0.90)",
            "sidebar_border": "rgba(232, 121, 249, 0.25)",
            "text": "#FAF5FF",
            "title": "#F472B6",
            "title_glow": "rgba(244, 114, 182, 0.45)",
            "msg_bg": "rgba(20, 10, 36, 0.74)",
            "msg_border": "rgba(244, 114, 182, 0.30)",
            "input_bg": "rgba(20, 10, 36, 0.88)",
            "placeholder": "#C084FC",
            "accent": "#EC4899",
            "badge_bg": "rgba(38, 16, 64, 0.92)",
            "badge_text": "#F9A8D4",
            "badge_border": "rgba(244, 114, 182, 0.4)",
            "note_bg": "rgba(38, 16, 64, 0.85)",
            "note_text": "#F3E8FF",
        },
        "Emoji": {
            "bg": "linear-gradient(135deg, #FFF0F7 0%, #FFD6EC 35%, #E5D4FF 70%, #CFF0FF 100%)",
            "sidebar": "rgba(255, 246, 252, 0.90)",
            "sidebar_border": "rgba(255, 255, 255, 0.95)",
            "text": "#3B124A",
            "title": "#9D174D",
            "title_glow": "rgba(255, 255, 255, 0.95)",
            "msg_bg": "rgba(255, 255, 255, 0.78)",
            "msg_border": "rgba(255, 255, 255, 0.95)",
            "input_bg": "rgba(255, 255, 255, 0.90)",
            "placeholder": "#9333EA",
            "accent": "#C026D3",
            "badge_bg": "rgba(255, 255, 255, 0.92)",
            "badge_text": "#86198F",
            "badge_border": "rgba(232, 121, 249, 0.6)",
            "note_bg": "rgba(250, 232, 255, 0.90)",
            "note_text": "#581C87",
        },
    }
    t = temalar.get(kod, temalar["Sade"])
    return f"""
    <style>
    .stApp {{ background: {t['bg']}; background-attachment: fixed; color: {t['text']}; }}
    .main .block-container {{ max-width: 860px; padding-top: 2rem; }}
    header[data-testid="stHeader"] {{ background-color: transparent !important; }}
    section[data-testid="stSidebar"] {{ background: {t['sidebar']} !important; border-right: 1.5px solid {t['sidebar_border']} !important; }}
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4, section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{ color: {t['text']} !important; }}
    section[data-testid="stSidebar"] .stButton button {{ border-radius: 14px !important; font-weight: 600 !important; text-align: left !important; }}
    h1 {{ color: {t['title']} !important; text-shadow: 0 2px 14px {t['title_glow']}; font-weight: 800 !important; }}
    [data-testid="stChatMessage"] {{ background: {t['msg_bg']} !important; border: 1.5px solid {t['msg_border']} !important; border-radius: 22px !important; padding: 14px 18px !important; margin-bottom: 12px !important; box-shadow: 0 8px 24px rgba(0,0,0,0.12) !important; }}
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] span {{ color: {t['text']} !important; font-size: 1.02rem; }}
    [data-testid="stBottom"] > div {{ background: transparent !important; }}
    [data-testid="stChatInput"] {{ background: {t['input_bg']} !important; border: 2px solid {t['msg_border']} !important; border-radius: 26px !important; box-shadow: 0 6px 22px rgba(0,0,0,0.16) !important; }}
    [data-testid="stChatInput"] textarea {{ color: {t['text']} !important; font-weight: 500 !important; }}
    [data-testid="stChatInput"] textarea::placeholder {{ color: {t['placeholder']} !important; }}
    [data-testid="stChatInput"] button {{ color: {t['accent']} !important; }}
    [data-testid="stSpinner"] > div {{ background: {t['badge_bg']}; border: 1.5px solid {t['badge_border']}; padding: 8px 16px; border-radius: 18px; color: {t['badge_text']} !important; font-weight: 600; display: inline-flex; align-items: center; }}
    .welcome-card {{ background: {t['msg_bg']}; border: 1.5px solid {t['msg_border']}; border-radius: 22px; padding: 22px; margin: 16px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.10); }}
    .welcome-card h3 {{ color: {t['title']} !important; margin-top: 0; }}
    .welcome-card p {{ color: {t['text']} !important; margin-bottom: 0; }}
    .model-badge {{ font-size: 0.78rem; color: {t['badge_text']}; background: {t['badge_bg']}; border: 1px solid {t['badge_border']}; padding: 4px 12px; border-radius: 12px; display: inline-block; margin-top: 8px; font-weight: 700; }}
    .fallback-note {{ font-size: 0.74rem; color: {t['note_text']}; background: {t['note_bg']}; border-left: 3px solid {t['accent']}; padding: 5px 10px; border-radius: 8px; margin-top: 6px; }}
    .effect-layer {{ position: fixed; inset: 0; width: 100vw; height: 100vh; pointer-events: none; overflow: hidden; z-index: 0; }}
    .rain-item {{ position: absolute; top: -10vh; opacity: 0.88; user-select: none; will-change: transform; animation: fallDown linear infinite; }}
    .star-item {{ text-shadow: 0 0 10px rgba(253, 224, 71, 0.85); }}
    .snow-item {{ color: #FFFFFF; text-shadow: 0 0 8px rgba(255, 255, 255, 0.95); animation-name: snowFall; }}
    .meteor-item {{ position: absolute; top: -150px; width: 3px; border-radius: 999px; background: linear-gradient(to bottom, rgba(255,255,255,0), rgba(244,114,182,0.9), #FFFFFF); box-shadow: 0 0 12px rgba(244,114,182,0.85); will-change: transform; animation: meteorFall linear infinite; }}
    @keyframes fallDown {{ 0% {{ transform: translateY(-10vh) rotate(0deg); opacity: 0; }} 10% {{ opacity: 0.92; }} 90% {{ opacity: 0.88; }} 100% {{ transform: translateY(115vh) rotate(360deg); opacity: 0; }} }}
    @keyframes snowFall {{ 0% {{ transform: translate3d(0,-10vh,0) rotate(0deg); opacity: 0; }} 10% {{ opacity: 0.96; }} 50% {{ transform: translate3d(22px,55vh,0) rotate(180deg); }} 100% {{ transform: translate3d(-15px,115vh,0) rotate(360deg); opacity: 0; }} }}
    @keyframes meteorFall {{ 0% {{ transform: translate3d(0,-150px,0) rotate(25deg); opacity: 0; }} 10% {{ opacity: 1; }} 85% {{ opacity: 0.92; }} 100% {{ transform: translate3d(-45vw,120vh,0) rotate(25deg); opacity: 0; }} }}
    </style>
    """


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
    st.markdown("#### 📸 Nano Banana Fotoğraf Modu")
    st.session_state.image_mode = st.toggle(
        "📸 Sadece Gerçek Fotoğraf Çek",
        value=st.session_state.image_mode,
        help="Açık olduğunda Niko yazdığın her şeyi Nano Banana ile gerçek fotoğrafa dönüştürür.",
    )

    st.markdown("---")
    st.markdown("#### 🎨 Arka Plan & Efekt")
    secenekler = list(EFEKTLER.keys())
    st.session_state.bg_effect = st.radio(
        "Arka Plan",
        options=secenekler,
        format_func=lambda x: EFEKTLER[x],
        index=secenekler.index(st.session_state.bg_effect),
        label_visibility="collapsed",
    )


st.markdown(tema_css_uret(st.session_state.bg_effect), unsafe_allow_html=True)

efekt_html = efekt_html_uret(st.session_state.bg_effect)
if efekt_html:
    st.markdown(efekt_html, unsafe_allow_html=True)

active_chat = st.session_state.chats[st.session_state.active_id]
active_messages = active_chat["messages"]

st.title("🦄 Niko:ALLSTAR")

if not active_messages:
    st.markdown(
        """
        <div class="welcome-card">
            <h3>Selam patron! Atölye hazır. 🛠️</h3>
            <p>
                Arduino ve kodlama sorularını sorabilir ya da <b>"masada duran çizgi izleyen robot fotoğrafı oluştur"</b>
                diyerek Nano Banana motoruyla gerçekçi fotoğraflar çektirebilirsin! 📸
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

for idx, msg in enumerate(active_messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("generated_image_bytes"):
            st.image(msg["generated_image_bytes"], caption="Niko • Nano Banana Kamerası 📸", use_container_width=True)
            st.download_button(
                label="⬇️ Fotoğrafı İndir",
                data=msg["generated_image_bytes"],
                file_name=f"niko_foto_{idx}.jpg",
                mime="image/jpeg",
                key=f"dl_{st.session_state.active_id}_{idx}",
            )
        if msg["role"] == "assistant" and "model_used" in msg:
            st.markdown(
                f"<div class='model-badge'>🌸 Aktif Motor: {msg['model_used']}</div>",
                unsafe_allow_html=True,
            )
            if msg.get("fallback_note"):
                st.markdown(
                    f"<div class='fallback-note'>ℹ️ Bilgi: {msg['fallback_note']}</div>",
                    unsafe_allow_html=True,
                )

if prompt := st.chat_input("Niko'ya soru sor veya gerçek fotoğraf oluşturmasını iste..."):
    baslik_degisti = False
    if active_chat["title"] == "Yeni Sohbet":
        temiz = prompt.strip().replace("\n", " ")
        active_chat["title"] = temiz[:26] + ("..." if len(temiz) > 26 else "")
        baslik_degisti = True

    st.chat_message("user").markdown(prompt)
    active_messages.append({"role": "user", "content": prompt})

    prompt_lower = prompt.lower()
    visual_words = ["fotoğraf", "görsel", "resim", "resmi", "kare çek", "foto ", "photo", "image"]
    is_image_request = st.session_state.image_mode or any(w in prompt_lower for w in visual_words)

    with st.chat_message("assistant"):
        spinner_txt = "📸 Nano Banana gerçek fotoğraf çekiyor..." if is_image_request else "🦄🌸🎀 Niko atölyede düşünüyor..."
        with st.spinner(spinner_txt):
            ans, engine, done = "", "", False
            gem_errors = []
            fallback_note = ""
            gen_img_bytes = None

            try:
                gemini_client, groq_client = get_clients()
            except Exception as err:
                st.error(f"API anahtarları yüklenemedi (Secrets kontrol et): {err}")
                st.stop()

            if is_image_request:
                real_photo_prompt = fotograf_promptu_hazirla(gemini_client, prompt)

                # 1. Nano Banana (Google Gemini Native Image)
                gen_img_bytes, nb_engine, nb_errs = nano_banana_fotograf_uret(gemini_client, real_photo_prompt)
                if gen_img_bytes:
                    ans = f"Buyur patron! İstediğin **'{prompt}'** gerçek fotoğraf karesini Nano Banana ile çektim: 📸"
                    st.markdown(ans)
                    st.image(gen_img_bytes, caption="Niko • Nano Banana Kamerası 📸", use_container_width=True)
                    st.download_button(
                        label="⬇️ Fotoğrafı İndir",
                        data=gen_img_bytes,
                        file_name=f"niko_foto_{len(active_messages)}.jpg",
                        mime="image/jpeg",
                        key=f"dl_now_{st.session_state.active_id}_{len(active_messages)}",
                    )
                    engine = nb_engine
                    done = True
                else:
                    gem_errors.extend(nb_errs)

                # 2. Yedek Gerçekçi Fotoğraf Motoru (FLUX)
                if not done:
                    try:
                        encoded = urllib.parse.quote(real_photo_prompt)
                        seed = random.randint(1, 999999)
                        url = f"https://image.pollinations.ai/p/{encoded}?width=1024&height=768&seed={seed}&model=flux&nologo=true"
                        resp = requests.get(url, timeout=20.0)
                        if resp.status_code == 200 and len(resp.content) > 1000:
                            gen_img_bytes = resp.content
                            ans = f"Buyur patron! İstediğin **'{prompt}'** gerçek fotoğraf karesini çektim: 📸"
                            st.markdown(ans)
                            st.image(gen_img_bytes, caption="Niko Kamerası 📸", use_container_width=True)
                            st.download_button(
                                label="⬇️ Fotoğrafı İndir",
                                data=gen_img_bytes,
                                file_name=f"niko_foto_{len(active_messages)}.jpg",
                                mime="image/jpeg",
                                key=f"dl_flux_{st.session_state.active_id}_{len(active_messages)}",
                            )
                            engine = "Niko Fotoğraf Motoru (FLUX)"
                            if gem_errors:
                                fallback_note = f"{gem_errors[0]} nedeniyle yedek fotoğraf motoru kullanıldı."
                            done = True
                        else:
                            gem_errors.append("Yedek fotoğraf motoru yanıt vermedi.")
                    except Exception as f_err:
                        gem_errors.append(f"FLUX Hatası: {str(f_err)[:60]}")

            # Metin yanıtı
            if not done:
                is_sys = any(k in prompt_lower for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"])
                recent = active_messages[-4:]

                for gm in get_active_gemini_models(gemini_client):
                    if done:
                        break
                    try:
                        ep = (
                            f"{prompt}\n\n[Sistem Notu: Bu yanıtı Google Gemini ({gm}) üzerinden verdiğini açıkça yaz.]"
                            if is_sys
                            else prompt
                        )
                        contents = [
                            types.Content(
                                role="user" if m["role"] == "user" else "model",
                                parts=[types.Part.from_text(text=ep if i == len(recent) - 1 else m["content"])],
                            )
                            for i, m in enumerate(recent)
                        ]
                        stream = gemini_client.models.generate_content_stream(
                            model=gm,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                system_instruction=sistem_komutu,
                                temperature=0.75,
                                max_output_tokens=320,
                            ),
                        )
                        chunks = [c.text for c in stream if c.text]
                        if chunks:
                            ans = st.write_stream(iter(chunks)) or "".join(chunks)
                            engine = f"Google Gemini ({gm})"
                            done = True
                    except Exception as gem_err:
                        gem_errors.append(f"{gm}: {gemini_hata_ozeti(str(gem_err))}")

                if not done:
                    fallback_note = " | ".join(gem_errors) if gem_errors else "Gemini yanıt vermedi"
                    last_err = ""
                    for gm in get_active_groq_models(groq_client):
                        try:
                            g_msgs = [{"role": "system", "content": sistem_komutu}]
                            for i, m in enumerate(recent):
                                txt = (
                                    f"{prompt}\n\n[Sistem Notu: Gemini kotası dolu olduğu için yanıtı Groq ({gm}) üzerinden verdiğini açıkça yaz.]"
                                    if (i == len(recent) - 1 and is_sys)
                                    else m["content"]
                                )
                                g_msgs.append({"role": m["role"], "content": txt})
                            g_stream = groq_client.chat.completions.create(
                                model=gm,
                                messages=g_msgs,
                                stream=True,
                                temperature=0.75,
                                max_tokens=320,
                            )
                            chunks = [c.choices[0].delta.content for c in g_stream if c.choices[0].delta.content]
                            if chunks:
                                ans = st.write_stream(iter(chunks)) or "".join(chunks)
                                engine = f"Groq ({gm}) [Yedek Devrede]"
                                done = True
                                break
                        except Exception as e:
                            last_err = str(e)

                    if not done:
                        ans = f"Patron şu an bağlantıda sorun var. (Detay: {last_err or 'API anahtarlarını kontrol et'})"
                        st.warning(ans)
                        engine = "Bağlantı Bekleniyor"

                if is_sys and engine not in ans and "Bağlantı" not in engine:
                    note = f"\n\n*Sistem Bilgisi:* Bu yanıt şu an **`{engine}`** üzerinden üretildi."
                    st.markdown(note)
                    ans += note

            st.markdown(
                f"<div class='model-badge'>🌸 Aktif Motor: {engine}</div>",
                unsafe_allow_html=True,
            )
            if fallback_note:
                st.markdown(
                    f"<div class='fallback-note'>ℹ️ Bilgi: {fallback_note}</div>",
                    unsafe_allow_html=True,
                )

            assistant_entry = {
                "role": "assistant",
                "content": ans,
                "model_used": engine,
                "fallback_note": fallback_note,
            }
            if gen_img_bytes:
                assistant_entry["generated_image_bytes"] = gen_img_bytes
            active_messages.append(assistant_entry)

    if baslik_degisti:
        st.rerun()

# --- KOD SONU ---
