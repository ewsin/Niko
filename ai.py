import random
import time
import uuid
from datetime import datetime
from google import genai
from google.genai import types
from groq import Groq
import streamlit as st

st.set_page_config(page_title="Niko:ALLSTAR", page_icon="🦄", layout="wide")


@st.cache_resource
def get_clients():
    gem_key = st.secrets["API_KEY"].strip()
    grq_key = st.secrets["GROQ_API_KEY"].strip()
    gem = genai.Client(api_key=gem_key)
    grq = Groq(api_key=grq_key, timeout=15.0)
    return gem, grq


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


sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino öğreten hızlı, esprili ve atik bir atölye asistanısın.
KİMLİK VE KURALLAR:
- Kullanıcıya "patron,kızlar" de.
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

if "reactive_theme" not in st.session_state:
    st.session_state.reactive_theme = True

if "real_clock_sunset" not in st.session_state:
    st.session_state.real_clock_sunset = False

if "override_effect" not in st.session_state:
    st.session_state.override_effect = None

if "override_until" not in st.session_state:
    st.session_state.override_until = 0.0

if "override_reason" not in st.session_state:
    st.session_state.override_reason = ""

if "celebrate_until" not in st.session_state:
    st.session_state.celebrate_until = 0.0

EFEKTLER = {
    "Sade": "🌸 Sade (Pembe Atölye)",
    "Yildiz": "⭐ Yıldız Yağmuru (Gece Göğü)",
    "Kar": "❄️ Kar Yağışı (Kış Akşamı)",
    "Meteor": "☄️ Meteor Yağmuru (Uzay)",
    "Emoji": "🦄 Emoji Yağmuru (Gökkuşağı)",
    "Dalga": "🌊 Oynatımlı Su Dalgası (Mavi)",
    "GunBatimi": "🌅 Gerçek Gün Batımı (Batıp Doğan)",
    "Mavi": "💎 Okyanus Derinliği (Mavi)",
    "Kirmizi": "🚦 Kavşak Alarmı (Kırmızı)",
    "Yesil": "🌧️ Yağmurlu Orman (Yeşil)",
    "Mor": "🔮 Siber Ufuk (Mor)",
    "Turuncu": "🧡 Sıcak Ufuk & Bulut (Turuncu)",
    "Altin": "🏆 Şampiyonluk Işığı (Altın)",
    "Karanlik": "🖤 Ay & Sis (Karanlık)",
}

ERROR_KEYWORDS = [
    "error:",
    "exit status",
    "derleme hatası",
    "expected",
    "kısa devre",
    "yanmıyor",
    "çalışmıyor",
    "hata verdi",
    "429",
    "404",
]
SUCCESS_KEYWORDS = [
    "çalıştı",
    "derlendi",
    "tamamdır",
    "başardık",
    "hallettik",
    "düzeldi",
    "şampiyon",
]


def atmosfer_tepki_guncelle(metin: str, motor_hatasi: bool = False, kaynak: str = "user"):
    if not st.session_state.reactive_theme:
        return
    low = metin.lower()
    now = time.time()

    if kaynak == "user":
        if any(k in low for k in ERROR_KEYWORDS):
            st.session_state.override_effect = "Kirmizi"
            st.session_state.override_until = now + 6.0
            st.session_state.override_reason = "Derleme / Hata Alarmı"
        elif any(k in low for k in SUCCESS_KEYWORDS):
            st.session_state.override_effect = "Altin"
            st.session_state.override_until = now + 6.0
            st.session_state.override_reason = "Şampiyonluk Modu"
            st.session_state.celebrate_until = now + 4.0
    elif motor_hatasi:
        st.session_state.override_effect = "Kirmizi"
        st.session_state.override_until = now + 6.0
        st.session_state.override_reason = "Bağlantı Alarmı"


def aktif_tema_kodu() -> str:
    now = time.time()
    if st.session_state.override_effect:
        if now < st.session_state.override_until:
            return st.session_state.override_effect
        st.session_state.override_effect = None
        st.session_state.override_until = 0.0
        st.session_state.override_reason = ""
        st.rerun()
    return st.session_state.bg_effect


def saat_modu_css() -> str:
    if not st.session_state.real_clock_sunset or aktif_tema_kodu() != "GunBatimi":
        return ""
    saat = datetime.now().hour
    if 6 <= saat < 9:
        filter_val = "hue-rotate(-14deg) brightness(0.95) saturate(1.05)"
    elif 9 <= saat < 17:
        filter_val = "hue-rotate(-28deg) brightness(1.08) saturate(0.92)"
    elif 17 <= saat < 20:
        filter_val = "hue-rotate(0deg) brightness(1.0) saturate(1.18)"
    else:
        filter_val = "hue-rotate(42deg) brightness(0.45) saturate(0.85)"
    return f"""
    <style>
    .sunset-sky {{ animation: none !important; filter: {filter_val} !important; }}
    </style>
    """


def kutlama_html() -> str:
    if time.time() >= st.session_state.celebrate_until:
        return ""
    rng = random.Random(int(st.session_state.celebrate_until))
    parcalar = []
    for _ in range(28):
        x = rng.uniform(4, 96)
        delay = rng.uniform(-1.2, 0.2)
        dur = rng.uniform(2.2, 4.2)
        ikon = rng.choice(["🏆", "✨", "🎉", "⚡", "💛"])
        parcalar.append(
            f"<span class='confetti-item' style='left:{x:.1f}%;"
            f"animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s;'>{ikon}</span>"
        )
    return f"<div class='confetti-layer'>{''.join(parcalar)}</div>"


@st.cache_data
def efekt_html_uret(kod: str) -> str:
    if kod == "Sade":
        return ""

    if kod == "Dalga":
        return """
        <div class='effect-layer wave-layer'>
            <svg class='wave-svg wave-back' viewBox='0 0 1440 320' preserveAspectRatio='none'>
                <path fill='rgba(125, 211, 252, 0.34)' d='M0,192L48,181.3C96,171,192,149,288,165.3C384,181,480,235,576,245.3C672,256,768,224,864,197.3C960,171,1056,149,1152,165.3C1248,181,1344,235,1392,261.3L1440,288L1440,320L0,320Z'></path>
            </svg>
            <svg class='wave-svg wave-mid' viewBox='0 0 1440 320' preserveAspectRatio='none'>
                <path fill='rgba(56, 189, 248, 0.30)' d='M0,224L60,213.3C120,203,240,181,360,186.7C480,192,600,224,720,218.7C840,213,960,171,1080,160C1200,149,1320,171,1380,181.3L1440,192L1440,320L0,320Z'></path>
            </svg>
            <svg class='wave-svg wave-front' viewBox='0 0 1440 320' preserveAspectRatio='none'>
                <path fill='rgba(224, 242, 254, 0.28)' d='M0,256L80,245.3C160,235,320,213,480,218.7C640,224,800,256,960,250.7C1120,245,1280,203,1360,181.3L1440,160L1440,320L0,320Z'></path>
            </svg>
        </div>
        """

    if kod == "GunBatimi":
        return """
        <div class='effect-layer sunset-layer'>
            <div class='sunset-sky'></div>
            <div class='sunset-glow'></div>
            <div class='sunset-sun'></div>
            <div class='sunset-horizon'></div>
            <div class='sunset-reflection'></div>
        </div>
        """

    if kod == "Mavi":
        return """
        <div class='effect-layer scene-ocean'>
            <div class='ocean-rays'></div>
            <div class='ocean-surface'></div>
            <span class='bubble' style='left:10%;width:14px;height:14px;animation-duration:9s;animation-delay:-2s;'></span>
            <span class='bubble' style='left:24%;width:24px;height:24px;animation-duration:13s;animation-delay:-7s;'></span>
            <span class='bubble' style='left:42%;width:10px;height:10px;animation-duration:8s;animation-delay:-4s;'></span>
            <span class='bubble' style='left:59%;width:28px;height:28px;animation-duration:15s;animation-delay:-10s;'></span>
            <span class='bubble' style='left:76%;width:16px;height:16px;animation-duration:10.5s;animation-delay:-3s;'></span>
            <span class='bubble' style='left:90%;width:20px;height:20px;animation-duration:12s;animation-delay:-8s;'></span>
        </div>
        """

    if kod == "Kirmizi":
        return """
        <div class='effect-layer scene-alarm'>
            <div class='alarm-vignette'></div>
            <div class='alarm-beacon-left'></div>
            <div class='alarm-beacon-right'></div>
            <div class='alarm-grid'></div>
        </div>
        """

    if kod == "Yesil":
        return """
        <div class='effect-layer scene-forest'>
            <div class='forest-sky'></div>
            <div class='forest-rays'></div>
            <div class='forest-mist forest-mist-back'></div>
            <svg class='forest-trees forest-far' viewBox='0 0 1440 420' preserveAspectRatio='none'>
                <path fill='rgba(6, 56, 40, 0.72)' d='M0,420 L0,255 L45,190 L90,260 L135,175 L185,255 L235,165 L290,250 L340,185 L395,260 L450,160 L505,250 L560,180 L615,255 L675,155 L730,248 L790,175 L845,258 L905,162 L960,252 L1015,185 L1075,260 L1130,170 L1185,254 L1245,180 L1305,258 L1365,168 L1440,250 L1440,420 Z'></path>
            </svg>
            <svg class='forest-trees forest-mid' viewBox='0 0 1440 420' preserveAspectRatio='none'>
                <path fill='rgba(4, 39, 29, 0.88)' d='M0,420 L0,295 L60,205 L118,300 L178,185 L242,298 L302,210 L365,305 L428,175 L492,296 L556,200 L618,304 L685,165 L748,295 L815,202 L878,304 L942,178 L1006,298 L1070,208 L1136,304 L1202,182 L1266,298 L1335,204 L1440,292 L1440,420 Z'></path>
            </svg>
            <div class='forest-mist forest-mist-front'></div>
            <div class='forest-rain forest-rain-a'></div>
            <div class='forest-rain forest-rain-b'></div>
            <div class='forest-wet-floor'></div>
        </div>
        """

    if kod == "Mor":
        return """
        <div class='effect-layer scene-cyber'>
            <div class='cyber-sky'></div>
            <div class='cyber-sun'></div>
            <div class='cyber-floor'></div>
        </div>
        """

    if kod == "Turuncu":
        return """
        <div class='effect-layer scene-dusk'>
            <div class='dusk-sky'></div>
            <div class='dusk-orb'></div>
            <div class='dusk-clouds'></div>
            <div class='dusk-ridge'></div>
        </div>
        """

    if kod == "Altin":
        return """
        <div class='effect-layer scene-gold'>
            <div class='gold-halo'></div>
            <div class='gold-beams'></div>
            <div class='gold-dust'></div>
        </div>
        """

    if kod == "Karanlik":
        return """
        <div class='effect-layer scene-night'>
            <div class='night-stars'></div>
            <div class='night-moon'></div>
            <div class='night-fog'></div>
        </div>
        """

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
            "write_color": "#B81D5B",
            "title": "#B81D5B",
            "title_glow": "rgba(255, 255, 255, 0.9)",
            "msg_bg": "rgba(255, 255, 255, 0.76)",
            "msg_border": "rgba(255, 255, 255, 0.95)",
            "input_bg": "rgba(255, 255, 255, 0.92)",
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
            "write_color": "#FDE047",
            "title": "#FDE047",
            "title_glow": "rgba(253, 224, 71, 0.35)",
            "msg_bg": "rgba(15, 23, 42, 0.72)",
            "msg_border": "rgba(253, 224, 71, 0.28)",
            "input_bg": "rgba(15, 23, 42, 0.88)",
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
            "write_color": "#7DD3FC",
            "title": "#BAE6FD",
            "title_glow": "rgba(186, 230, 253, 0.45)",
            "msg_bg": "rgba(15, 30, 48, 0.70)",
            "msg_border": "rgba(186, 230, 253, 0.32)",
            "input_bg": "rgba(15, 30, 48, 0.88)",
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
            "write_color": "#F472B6",
            "title": "#F472B6",
            "title_glow": "rgba(244, 114, 182, 0.45)",
            "msg_bg": "rgba(20, 10, 36, 0.74)",
            "msg_border": "rgba(244, 114, 182, 0.30)",
            "input_bg": "rgba(20, 10, 36, 0.90)",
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
            "write_color": "#A21CAF",
            "title": "#9D174D",
            "title_glow": "rgba(255, 255, 255, 0.95)",
            "msg_bg": "rgba(255, 255, 255, 0.78)",
            "msg_border": "rgba(255, 255, 255, 0.95)",
            "input_bg": "rgba(255, 255, 255, 0.92)",
            "placeholder": "#9333EA",
            "accent": "#C026D3",
            "badge_bg": "rgba(255, 255, 255, 0.92)",
            "badge_text": "#86198F",
            "badge_border": "rgba(232, 121, 249, 0.6)",
            "note_bg": "rgba(250, 232, 255, 0.90)",
            "note_text": "#581C87",
        },
        "Dalga": {
            "bg": "linear-gradient(180deg, #06283D 0%, #0E4D72 52%, #137CA8 100%)",
            "sidebar": "rgba(6, 36, 56, 0.90)",
            "sidebar_border": "rgba(125, 211, 252, 0.30)",
            "text": "#E0F7FF",
            "write_color": "#67E8F9",
            "title": "#7DD3FC",
            "title_glow": "rgba(103, 232, 249, 0.45)",
            "msg_bg": "rgba(7, 45, 70, 0.74)",
            "msg_border": "rgba(125, 211, 252, 0.35)",
            "input_bg": "rgba(7, 45, 70, 0.90)",
            "placeholder": "#7DD3FC",
            "accent": "#22D3EE",
            "badge_bg": "rgba(10, 62, 92, 0.92)",
            "badge_text": "#A5F3FC",
            "badge_border": "rgba(103, 232, 249, 0.45)",
            "note_bg": "rgba(10, 62, 92, 0.85)",
            "note_text": "#CFFAFE",
        },
        "GunBatimi": {
            "bg": "linear-gradient(180deg, #F97316 0%, #FB7185 52%, #1E1B4B 100%)",
            "sidebar": "rgba(24, 14, 38, 0.86)",
            "sidebar_border": "rgba(253, 186, 116, 0.35)",
            "text": "#FFF7ED",
            "write_color": "#FDE68A",
            "title": "#FEF08A",
            "title_glow": "rgba(251, 146, 60, 0.55)",
            "msg_bg": "rgba(28, 16, 42, 0.68)",
            "msg_border": "rgba(253, 186, 116, 0.35)",
            "input_bg": "rgba(28, 16, 42, 0.86)",
            "placeholder": "#FDBA74",
            "accent": "#FB923C",
            "badge_bg": "rgba(42, 22, 56, 0.90)",
            "badge_text": "#FEF08A",
            "badge_border": "rgba(251, 146, 60, 0.50)",
            "note_bg": "rgba(42, 22, 56, 0.84)",
            "note_text": "#FFEDD5",
        },
        "Mavi": {
            "bg": "linear-gradient(180deg, #0284C7 0%, #0369A1 45%, #082F49 100%)",
            "sidebar": "rgba(7, 36, 59, 0.90)",
            "sidebar_border": "rgba(186, 230, 253, 0.35)",
            "text": "#F0F9FF",
            "write_color": "#7DD3FC",
            "title": "#BAE6FD",
            "title_glow": "rgba(125, 211, 252, 0.45)",
            "msg_bg": "rgba(9, 46, 75, 0.72)",
            "msg_border": "rgba(186, 230, 253, 0.35)",
            "input_bg": "rgba(9, 46, 75, 0.90)",
            "placeholder": "#7DD3FC",
            "accent": "#38BDF8",
            "badge_bg": "rgba(12, 62, 99, 0.92)",
            "badge_text": "#BAE6FD",
            "badge_border": "rgba(125, 211, 252, 0.45)",
            "note_bg": "rgba(12, 62, 99, 0.86)",
            "note_text": "#E0F2FE",
        },
        "Kirmizi": {
            "bg": "radial-gradient(circle at 50% 45%, #7F1D1D 0%, #2B070B 75%)",
            "sidebar": "rgba(38, 8, 12, 0.92)",
            "sidebar_border": "rgba(254, 202, 202, 0.28)",
            "text": "#FEF2F2",
            "write_color": "#FCA5A5",
            "title": "#FECACA",
            "title_glow": "rgba(248, 113, 113, 0.45)",
            "msg_bg": "rgba(56, 12, 18, 0.78)",
            "msg_border": "rgba(252, 165, 165, 0.35)",
            "input_bg": "rgba(56, 12, 18, 0.92)",
            "placeholder": "#FCA5A5",
            "accent": "#EF4444",
            "badge_bg": "rgba(82, 17, 25, 0.94)",
            "badge_text": "#FECACA",
            "badge_border": "rgba(248, 113, 113, 0.45)",
            "note_bg": "rgba(82, 17, 25, 0.88)",
            "note_text": "#FEE2E2",
        },
        "Yesil": {
            "bg": "linear-gradient(180deg, #0B241C 0%, #13382B 52%, #071712 100%)",
            "sidebar": "rgba(6, 26, 20, 0.90)",
            "sidebar_border": "rgba(167, 243, 208, 0.28)",
            "text": "#ECFDF5",
            "write_color": "#6EE7B7",
            "title": "#A7F3D0",
            "title_glow": "rgba(52, 211, 153, 0.40)",
            "msg_bg": "rgba(9, 36, 27, 0.74)",
            "msg_border": "rgba(110, 231, 183, 0.34)",
            "input_bg": "rgba(9, 36, 27, 0.90)",
            "placeholder": "#6EE7B7",
            "accent": "#10B981",
            "badge_bg": "rgba(13, 52, 39, 0.92)",
            "badge_text": "#A7F3D0",
            "badge_border": "rgba(52, 211, 153, 0.45)",
            "note_bg": "rgba(13, 52, 39, 0.86)",
            "note_text": "#D1FAE5",
        },
        "Mor": {
            "bg": "linear-gradient(180deg, #090314 0%, #2E1065 55%, #701A75 100%)",
            "sidebar": "rgba(26, 10, 48, 0.92)",
            "sidebar_border": "rgba(216, 180, 254, 0.28)",
            "text": "#F5F3FF",
            "write_color": "#D8B4FE",
            "title": "#E9D5FF",
            "title_glow": "rgba(192, 132, 252, 0.45)",
            "msg_bg": "rgba(42, 17, 74, 0.76)",
            "msg_border": "rgba(216, 180, 254, 0.35)",
            "input_bg": "rgba(42, 17, 74, 0.92)",
            "placeholder": "#C4B5FD",
            "accent": "#A855F7",
            "badge_bg": "rgba(59, 24, 102, 0.94)",
            "badge_text": "#E9D5FF",
            "badge_border": "rgba(192, 132, 252, 0.45)",
            "note_bg": "rgba(59, 24, 102, 0.88)",
            "note_text": "#EDE9FE",
        },
        "Turuncu": {
            "bg": "linear-gradient(180deg, #431407 0%, #9A3412 45%, #FDBA74 100%)",
            "sidebar": "rgba(50, 17, 7, 0.92)",
            "sidebar_border": "rgba(254, 215, 170, 0.28)",
            "text": "#FFF7ED",
            "write_color": "#FDBA74",
            "title": "#FED7AA",
            "title_glow": "rgba(251, 146, 60, 0.45)",
            "msg_bg": "rgba(74, 25, 10, 0.76)",
            "msg_border": "rgba(253, 186, 116, 0.35)",
            "input_bg": "rgba(74, 25, 10, 0.92)",
            "placeholder": "#FDBA74",
            "accent": "#F97316",
            "badge_bg": "rgba(102, 35, 14, 0.94)",
            "badge_text": "#FED7AA",
            "badge_border": "rgba(251, 146, 60, 0.45)",
            "note_bg": "rgba(102, 35, 14, 0.88)",
            "note_text": "#FFEDD5",
        },
        "Altin": {
            "bg": "radial-gradient(circle at 50% 35%, #713F12 0%, #2B2106 72%, #110C02 100%)",
            "sidebar": "rgba(36, 28, 8, 0.92)",
            "sidebar_border": "rgba(254, 240, 138, 0.30)",
            "text": "#FEFCE8",
            "write_color": "#FDE047",
            "title": "#FEF08A",
            "title_glow": "rgba(250, 204, 21, 0.45)",
            "msg_bg": "rgba(56, 43, 11, 0.78)",
            "msg_border": "rgba(253, 224, 71, 0.36)",
            "input_bg": "rgba(56, 43, 11, 0.92)",
            "placeholder": "#FDE047",
            "accent": "#EAB308",
            "badge_bg": "rgba(77, 59, 14, 0.94)",
            "badge_text": "#FEF08A",
            "badge_border": "rgba(250, 204, 21, 0.48)",
            "note_bg": "rgba(77, 59, 14, 0.88)",
            "note_text": "#FEF9C3",
        },
        "Karanlik": {
            "bg": "linear-gradient(180deg, #030712 0%, #0F172A 60%, #1E293B 100%)",
            "sidebar": "rgba(10, 12, 18, 0.94)",
            "sidebar_border": "rgba(148, 163, 184, 0.22)",
            "text": "#E2E8F0",
            "write_color": "#94A3B8",
            "title": "#F8FAFC",
            "title_glow": "rgba(226, 232, 240, 0.25)",
            "msg_bg": "rgba(20, 24, 34, 0.82)",
            "msg_border": "rgba(148, 163, 184, 0.25)",
            "input_bg": "rgba(20, 24, 34, 0.94)",
            "placeholder": "#64748B",
            "accent": "#CBD5E1",
            "badge_bg": "rgba(30, 36, 51, 0.95)",
            "badge_text": "#E2E8F0",
            "badge_border": "rgba(148, 163, 184, 0.35)",
            "note_bg": "rgba(30, 36, 51, 0.88)",
            "note_text": "#CBD5E1",
        },
    }
    t = temalar.get(kod, temalar["Sade"])
    return f"""
    <style>
    .stApp {{ background: {t['bg']}; background-attachment: fixed; color: {t['text']}; }}
    .main .block-container {{ max-width: 860px; padding-top: 2rem; position: relative; z-index: 1; }}
    header[data-testid="stHeader"] {{ background-color: transparent !important; }}
    section[data-testid="stSidebar"] {{ background: {t['sidebar']} !important; border-right: 1.5px solid {t['sidebar_border']} !important; z-index: 2; }}
    section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4, section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {{ color: {t['text']} !important; }}
    section[data-testid="stSidebar"] .stButton button {{ border-radius: 14px !important; font-weight: 600 !important; text-align: left !important; }}
    h1 {{ color: {t['title']} !important; text-shadow: 0 2px 14px {t['title_glow']}; font-weight: 800 !important; }}
    [data-testid="stChatMessage"] {{ background: {t['msg_bg']} !important; border: 1.5px solid {t['msg_border']} !important; border-radius: 22px !important; padding: 14px 18px !important; margin-bottom: 12px !important; box-shadow: 0 8px 24px rgba(0,0,0,0.12) !important; }}
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatMessage"] span {{ color: {t['text']} !important; font-size: 1.02rem; }}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p,
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) li {{
        color: {t['write_color']} !important;
        font-weight: 600 !important;
    }}
    [data-testid="stBottom"] > div {{ background: transparent !important; }}
    [data-testid="stChatInput"] {{ background: {t['input_bg']} !important; border: 2px solid {t['msg_border']} !important; border-radius: 26px !important; box-shadow: 0 6px 22px rgba(0,0,0,0.16) !important; }}
    [data-testid="stChatInput"] textarea,
    [data-testid="stChatInputTextArea"] {{
        color: {t['write_color']} !important;
        -webkit-text-fill-color: {t['write_color']} !important;
        caret-color: {t['write_color']} !important;
        font-weight: 600 !important;
    }}
    [data-testid="stChatInput"] textarea::placeholder,
    [data-testid="stChatInputTextArea"]::placeholder {{
        color: {t['placeholder']} !important;
        -webkit-text-fill-color: {t['placeholder']} !important;
        opacity: 0.85 !important;
    }}
    [data-testid="stChatInput"] button {{ color: {t['accent']} !important; }}
    [data-testid="stSpinner"] > div {{ background: {t['badge_bg']}; border: 1.5px solid {t['badge_border']}; padding: 8px 16px; border-radius: 18px; color: {t['badge_text']} !important; font-weight: 600; display: inline-flex; align-items: center; }}
    .welcome-card {{ background: {t['msg_bg']}; border: 1.5px solid {t['msg_border']}; border-radius: 22px; padding: 22px; margin: 16px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.10); }}
    .welcome-card h3 {{ color: {t['title']} !important; margin-top: 0; }}
    .welcome-card p {{ color: {t['text']} !important; margin-bottom: 0; }}
    .model-badge {{ font-size: 0.78rem; color: {t['badge_text']}; background: {t['badge_bg']}; border: 1px solid {t['badge_border']}; padding: 4px 12px; border-radius: 12px; display: inline-block; margin-top: 8px; font-weight: 700; }}
    .fallback-note {{ font-size: 0.74rem; color: {t['note_text']}; background: {t['note_bg']}; border-left: 3px solid {t['accent']}; padding: 5px 10px; border-radius: 8px; margin-top: 6px; }}
    .mood-pill {{ font-size: 0.80rem; color: {t['badge_text']}; background: {t['badge_bg']}; border: 1px solid {t['badge_border']}; padding: 5px 12px; border-radius: 999px; display: inline-block; margin-bottom: 12px; font-weight: 700; }}

    .effect-layer {{ position: fixed; inset: 0; width: 100vw; height: 100vh; pointer-events: none; overflow: hidden; z-index: 0; }}
    .confetti-layer {{ position: fixed; inset: 0; width: 100vw; height: 100vh; pointer-events: none; overflow: hidden; z-index: 3; }}
    .confetti-item {{ position: absolute; top: -8vh; font-size: 22px; animation: confettiFall linear forwards; }}
    .wave-svg {{ position: fixed; left: 0; bottom: 0; width: 200vw; height: 34vh; min-height: 180px; will-change: transform; }}
    .wave-back {{ animation: waveMoveLeft 14s linear infinite; opacity: 0.75; }}
    .wave-mid {{ animation: waveMoveRight 10s linear infinite; opacity: 0.85; }}
    .wave-front {{ animation: waveMoveLeft 7s linear infinite; opacity: 0.92; }}

    .sunset-sky {{ position: absolute; inset: 0; background: linear-gradient(180deg, #38BDF8 0%, #FDBA74 42%, #FB7185 74%, #312E81 100%); animation: skyCycle 28s ease-in-out infinite; }}
    .sunset-glow {{ position: absolute; left: 50%; bottom: 14%; width: 78vw; height: 42vh; transform: translateX(-50%); border-radius: 50%; background: radial-gradient(circle, rgba(254,240,138,0.65) 0%, rgba(251,113,133,0.35) 45%, rgba(251,113,133,0) 75%); filter: blur(18px); animation: glowCycle 28s ease-in-out infinite; }}
    .sunset-sun {{ position: absolute; left: 50%; bottom: 16%; width: 120px; height: 120px; margin-left: -60px; border-radius: 50%; background: radial-gradient(circle, #FFFBEB 0%, #FDE047 38%, #F97316 78%, rgba(234,88,12,0) 100%); box-shadow: 0 0 55px rgba(251, 146, 60, 0.95), 0 0 110px rgba(244, 63, 94, 0.55); animation: sunArc 28s ease-in-out infinite; }}
    .sunset-horizon {{ position: absolute; left: 0; right: 0; bottom: 0; height: 22vh; background: linear-gradient(180deg, rgba(15,23,42,0.18) 0%, rgba(15,23,42,0.78) 45%, rgba(6,10,24,0.96) 100%); }}
    .sunset-reflection {{ position: absolute; left: 50%; bottom: 3vh; width: 180px; height: 18vh; transform: translateX(-50%); background: repeating-linear-gradient(to bottom, rgba(254,240,138,0.45) 0px, rgba(254,240,138,0.45) 5px, rgba(251,113,133,0.08) 5px, rgba(251,113,133,0.08) 12px); filter: blur(3px); animation: sunArc 28s ease-in-out infinite; }}

    .scene-ocean {{ background: linear-gradient(180deg, #0284C7 0%, #0369A1 45%, #082F49 100%); }}
    .ocean-rays {{ position: absolute; inset: -15%; background: repeating-linear-gradient(108deg, rgba(224,242,254,0.16) 0px, rgba(224,242,254,0.16) 28px, transparent 28px, transparent 92px); filter: blur(8px); transform-origin: top center; animation: raySway 14s ease-in-out infinite; }}
    .ocean-surface {{ position: absolute; left: 0; right: 0; top: 0; height: 22vh; background: linear-gradient(180deg, rgba(186,230,253,0.38), transparent); }}
    .bubble {{ position: absolute; bottom: -40px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, rgba(255,255,255,0.85), rgba(125,211,252,0.18) 70%); box-shadow: inset 0 0 8px rgba(255,255,255,0.5); animation: bubbleRise linear infinite; }}

    .scene-alarm {{ background: radial-gradient(circle at 50% 45%, #7F1D1D 0%, #2B070B 75%); }}
    .alarm-vignette {{ position: absolute; inset: 0; box-shadow: inset 0 0 130px rgba(239,68,68,0.45); animation: alarmFlash 2.6s ease-in-out infinite; }}
    .alarm-beacon-left {{ position: absolute; left: 8%; top: 18%; width: 260px; height: 260px; border-radius: 50%; background: radial-gradient(circle, rgba(248,113,113,0.45), transparent 70%); filter: blur(18px); animation: beaconAlt 2.6s ease-in-out infinite; }}
    .alarm-beacon-right {{ position: absolute; right: 8%; top: 18%; width: 260px; height: 260px; border-radius: 50%; background: radial-gradient(circle, rgba(251,146,60,0.38), transparent 70%); filter: blur(18px); animation: beaconAlt 2.6s ease-in-out infinite reverse; }}
    .alarm-grid {{ position: absolute; inset: 0; background-image: linear-gradient(rgba(254,202,202,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(254,202,202,0.06) 1px, transparent 1px); background-size: 64px 64px; opacity: 0.6; }}

    .scene-forest {{ background: linear-gradient(180deg, #0B241C 0%, #13382B 52%, #071712 100%); }}
    .forest-sky {{ position: absolute; inset: 0; background: radial-gradient(circle at 50% 18%, rgba(167, 243, 208, 0.16), rgba(6, 36, 27, 0.55) 60%, rgba(4, 18, 13, 0.92) 100%); }}
    .forest-rays {{ position: absolute; inset: -18%; background: repeating-linear-gradient(104deg, rgba(209, 250, 229, 0.08) 0px, rgba(209, 250, 229, 0.08) 26px, transparent 26px, transparent 115px); filter: blur(10px); transform-origin: top center; animation: forestRaySway 16s ease-in-out infinite; }}
    .forest-trees {{ position: absolute; left: 0; right: 0; bottom: 0; width: 100%; height: 52vh; min-height: 240px; pointer-events: none; }}
    .forest-far {{ transform: translate3d(0, 8px, 0) scale(1.03); filter: blur(1.2px); }}
    .forest-mid {{ transform: translate3d(0, 24px, 0) scale(1.06); }}
    .forest-mist {{ position: absolute; left: -20%; right: -20%; height: 34vh; filter: blur(22px); pointer-events: none; }}
    .forest-mist-back {{ bottom: 18vh; background: radial-gradient(ellipse at 50% 60%, rgba(167, 243, 208, 0.16), transparent 72%); animation: mistDriftLeft 24s ease-in-out infinite alternate; }}
    .forest-mist-front {{ bottom: 2vh; background: radial-gradient(ellipse at 50% 70%, rgba(209, 250, 229, 0.14), transparent 75%); animation: mistDriftRight 18s ease-in-out infinite alternate; }}
    .forest-rain {{ position: absolute; inset: -25% -15%; background-image: repeating-linear-gradient(102deg, rgba(209, 250, 229, 0.0) 0px, rgba(209, 250, 229, 0.0) 18px, rgba(209, 250, 229, 0.24) 19px, rgba(209, 250, 229, 0.0) 21px); background-size: 140px 260px; pointer-events: none; }}
    .forest-rain-a {{ animation: rainPourA 0.85s linear infinite; opacity: 0.55; }}
    .forest-rain-b {{ animation: rainPourB 1.25s linear infinite; opacity: 0.35; filter: blur(0.6px); }}
    .forest-wet-floor {{ position: absolute; left: 0; right: 0; bottom: 0; height: 14vh; background: linear-gradient(180deg, rgba(6, 36, 27, 0.0), rgba(110, 231, 183, 0.12) 45%, rgba(3, 14, 10, 0.95) 100%); }}

    .scene-cyber {{ background: linear-gradient(180deg, #090314 0%, #2E1065 55%, #701A75 100%); }}
    .cyber-sky {{ position: absolute; inset: 0; background: radial-gradient(circle at 50% 38%, rgba(232,121,249,0.35), transparent 62%); }}
    .cyber-sun {{ position: absolute; left: 50%; bottom: 26%; width: 210px; height: 210px; transform: translateX(-50%); border-radius: 50%; background: repeating-linear-gradient(to bottom, #FDE047 0px, #F472B6 24px, #C026D3 44px, rgba(192,38,211,0) 48px, #C026D3 54px); box-shadow: 0 0 60px rgba(232,121,249,0.65); animation: sunBreath 9s ease-in-out infinite; }}
    .cyber-floor {{ position: absolute; left: -20%; right: -20%; bottom: 0; height: 34vh; background: linear-gradient(180deg, rgba(24,8,48,0.2), rgba(10,3,24,0.92)), repeating-linear-gradient(90deg, rgba(217,70,239,0.28) 0 2px, transparent 2px 64px), repeating-linear-gradient(0deg, rgba(34,211,238,0.22) 0 2px, transparent 2px 32px); transform: perspective(500px) rotateX(58deg); transform-origin: bottom; animation: gridScroll 5s linear infinite; }}

    .scene-dusk {{ background: linear-gradient(180deg, #431407 0%, #9A3412 45%, #FDBA74 100%); }}
    .dusk-orb {{ position: absolute; left: 50%; bottom: 22%; width: 170px; height: 170px; transform: translateX(-50%); border-radius: 50%; background: radial-gradient(circle, #FFFBEB 0%, #FDE047 35%, #EA580C 80%, transparent 100%); box-shadow: 0 0 80px rgba(251,146,60,0.85); animation: sunBreath 12s ease-in-out infinite; }}
    .dusk-clouds {{ position: absolute; left: -20%; right: -20%; bottom: 18%; height: 22vh; background: radial-gradient(ellipse at 25% 50%, rgba(254,215,170,0.35), transparent 60%), radial-gradient(ellipse at 75% 40%, rgba(251,146,60,0.32), transparent 65%); filter: blur(16px); animation: cloudDrift 18s ease-in-out infinite alternate; }}
    .dusk-ridge {{ position: absolute; left: 0; right: 0; bottom: 0; height: 20vh; clip-path: polygon(0 65%, 14% 38%, 29% 72%, 47% 30%, 66% 68%, 83% 42%, 100% 74%, 100% 100%, 0 100%); background: linear-gradient(180deg, #270C05, #0F0503); }}

    .scene-gold {{ background: radial-gradient(circle at 50% 35%, #713F12 0%, #2B2106 72%, #110C02 100%); }}
    .gold-halo {{ position: absolute; left: 50%; top: 35%; width: 360px; height: 360px; transform: translate(-50%, -50%); border-radius: 50%; background: radial-gradient(circle, rgba(254,240,138,0.35), rgba(234,179,8,0.08) 55%, transparent 72%); filter: blur(14px); animation: sunBreath 8s ease-in-out infinite; }}
    .gold-beams {{ position: absolute; inset: -30%; background: repeating-conic-gradient(from 0deg at 50% 35%, rgba(253,224,71,0.14) 0deg 8deg, transparent 8deg 24deg); animation: spinSlow 45s linear infinite; }}
    .gold-dust {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(254,249,195,0.55) 1.2px, transparent 1.2px); background-size: 54px 54px; animation: driftSlow 22s linear infinite; }}

    .scene-night {{ background: linear-gradient(180deg, #030712 0%, #0F172A 60%, #1E293B 100%); }}
    .night-stars {{ position: absolute; inset: 0; background-image: radial-gradient(rgba(248,250,252,0.65) 1px, transparent 1px), radial-gradient(rgba(148,163,184,0.4) 1px, transparent 1px); background-size: 90px 90px, 145px 145px; background-position: 0 0, 40px 60px; animation: twinkle 7s ease-in-out infinite; }}
    .night-moon {{ position: absolute; right: 12%; top: 12%; width: 96px; height: 96px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #F8FAFC 0%, #CBD5E1 65%, #475569 100%); box-shadow: 0 0 45px rgba(226,232,240,0.45), inset -14px -10px 20px rgba(15,23,42,0.45); }}
    .night-fog {{ position: absolute; left: -15%; right: -15%; bottom: 0; height: 26vh; background: linear-gradient(180deg, transparent, rgba(15,23,42,0.75) 65%, rgba(2,6,23,0.95)); filter: blur(10px); animation: cloudDrift 20s ease-in-out infinite alternate; }}

    .rain-item {{ position: absolute; top: -10vh; opacity: 0.88; user-select: none; will-change: transform; animation: fallDown linear infinite; }}
    .star-item {{ text-shadow: 0 0 10px rgba(253, 224, 71, 0.85); }}
    .snow-item {{ color: #FFFFFF; text-shadow: 0 0 8px rgba(255, 255, 255, 0.95); animation-name: snowFall; }}
    .meteor-item {{ position: absolute; top: -150px; width: 3px; border-radius: 999px; background: linear-gradient(to bottom, rgba(255,255,255,0), rgba(244,114,182,0.9), #FFFFFF); box-shadow: 0 0 12px rgba(244,114,182,0.85); will-change: transform; animation: meteorFall linear infinite; }}

    @keyframes confettiFall {{ 0% {{ transform: translateY(-8vh) rotate(0deg); opacity: 0; }} 12% {{ opacity: 1; }} 100% {{ transform: translateY(108vh) rotate(540deg); opacity: 0; }} }}
    @keyframes sunArc {{ 0% {{ transform: translate3d(-24vw, 0, 0) scale(1.0); opacity: 0.95; }} 25% {{ transform: translate3d(0, 14vh, 0) scale(1.12); opacity: 0.85; }} 50% {{ transform: translate3d(24vw, 30vh, 0) scale(0.85); opacity: 0.12; }} 75% {{ transform: translate3d(0, 14vh, 0) scale(1.06); opacity: 0.75; }} 100% {{ transform: translate3d(-24vw, 0, 0) scale(1.0); opacity: 0.95; }} }}
    @keyframes skyCycle {{ 0% {{ filter: hue-rotate(0deg) brightness(1.02); }} 35% {{ filter: hue-rotate(-18deg) brightness(0.78); }} 55% {{ filter: hue-rotate(38deg) brightness(0.42); }} 80% {{ filter: hue-rotate(-12deg) brightness(0.84); }} 100% {{ filter: hue-rotate(0deg) brightness(1.02); }} }}
    @keyframes glowCycle {{ 0% {{ opacity: 0.9; transform: translateX(-50%) scale(1); }} 50% {{ opacity: 0.18; transform: translateX(-50%) scale(0.75); }} 100% {{ opacity: 0.9; transform: translateX(-50%) scale(1); }} }}
    @keyframes waveMoveLeft {{ 0% {{ transform: translate3d(0, 0, 0); }} 100% {{ transform: translate3d(-50vw, 0, 0); }} }}
    @keyframes waveMoveRight {{ 0% {{ transform: translate3d(-50vw, 0, 0); }} 100% {{ transform: translate3d(0, 0, 0); }} }}
    @keyframes raySway {{ 0%, 100% {{ transform: translateX(-3%) rotate(-2deg); }} 50% {{ transform: translateX(3%) rotate(2deg); }} }}
    @keyframes bubbleRise {{ 0% {{ transform: translateY(0) scale(0.85); opacity: 0; }} 15% {{ opacity: 0.85; }} 100% {{ transform: translateY(-115vh) scale(1.2); opacity: 0; }} }}
    @keyframes alarmFlash {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 1; }} }}
    @keyframes beaconAlt {{ 0%, 100% {{ opacity: 0.25; transform: scale(0.95); }} 50% {{ opacity: 0.95; transform: scale(1.12); }} }}
    @keyframes forestRaySway {{ 0%, 100% {{ transform: translateX(-2%) rotate(-1.5deg); opacity: 0.55; }} 50% {{ transform: translateX(3%) rotate(1.5deg); opacity: 0.95; }} }}
    @keyframes mistDriftLeft {{ 0% {{ transform: translateX(-5%); }} 100% {{ transform: translateX(5%); }} }}
    @keyframes mistDriftRight {{ 0% {{ transform: translateX(5%); }} 100% {{ transform: translateX(-5%); }} }}
    @keyframes rainPourA {{ 0% {{ transform: translate3d(0, -140px, 0); }} 100% {{ transform: translate3d(-35px, 140px, 0); }} }}
    @keyframes rainPourB {{ 0% {{ transform: translate3d(0, -220px, 0); }} 100% {{ transform: translate3d(-55px, 220px, 0); }} }}
    @keyframes sunBreath {{ 0%, 100% {{ transform: translateX(-50%) scale(0.96); opacity: 0.88; }} 50% {{ transform: translateX(-50%) scale(1.06); opacity: 1; }} }}
    @keyframes gridScroll {{ 0% {{ background-position: 0 0, 0 0; }} 100% {{ background-position: 0 0, 0 64px; }} }}
    @keyframes cloudDrift {{ 0% {{ transform: translateX(-4%); }} 100% {{ transform: translateX(4%); }} }}
    @keyframes driftSlow {{ 0% {{ transform: translateY(0); }} 100% {{ transform: translateY(-54px); }} }}
    @keyframes spinSlow {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: 0.55; }} 50% {{ opacity: 1; }} }}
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
    st.markdown("#### 🎨 Arka Plan & Efekt")
    secenekler = list(EFEKTLER.keys())
    st.session_state.bg_effect = st.radio(
        "Arka Plan",
        options=secenekler,
        format_func=lambda x: EFEKTLER[x],
        index=secenekler.index(st.session_state.bg_effect),
        label_visibility="collapsed",
    )

    st.session_state.reactive_theme = st.toggle(
        "⚡ Sohbete Tepki Veren Sahne",
        value=st.session_state.reactive_theme,
    )
    st.session_state.real_clock_sunset = st.toggle(
        "🕒 Gerçek Saatle Gün Batımı",
        value=st.session_state.real_clock_sunset,
    )
    if st.session_state.override_effect and st.button("↩️ Seçili Temaya Dön", use_container_width=True):
        st.session_state.override_effect = None
        st.session_state.override_until = 0.0
        st.session_state.override_reason = ""
        st.rerun()


aktif_tema = aktif_tema_kodu()
st.markdown(tema_css_uret(aktif_tema), unsafe_allow_html=True)
st.markdown(saat_modu_css(), unsafe_allow_html=True)

efekt_html = efekt_html_uret(aktif_tema)
if efekt_html:
    st.markdown(efekt_html, unsafe_allow_html=True)

kutlama = kutlama_html()
if kutlama:
    st.markdown(kutlama, unsafe_allow_html=True)

active_chat = st.session_state.chats[st.session_state.active_id]
active_messages = active_chat["messages"]

st.title("🦄 Niko:ALLSTAR")

if st.session_state.override_reason:
    kalan = max(0, int(st.session_state.override_until - time.time()))
    st.markdown(
        f"<div class='mood-pill'>⚡ Canlı Atmosfer: {st.session_state.override_reason} ({kalan} sn)</div>",
        unsafe_allow_html=True,
    )

if not active_messages:
    st.markdown(
        """
        <div class="welcome-card">
            <h3>Selam patron! Atölye hazır. 🛠️</h3>
            <p>
                Arduino, sensörler, motor sürücüler veya kod mantığı hakkında ne takıldıysa sorabilirsin.
                Hata yapıştırırsan sahne 6 sn alarm moduna geçer ve sonra eski temaya döner.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

for msg in active_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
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

if prompt := st.chat_input("Niko'ya bir görev ver veya Arduino sorusu sor..."):
    baslik_degisti = False
    if active_chat["title"] == "Yeni Sohbet":
        temiz = prompt.strip().replace("\n", " ")
        active_chat["title"] = temiz[:26] + ("..." if len(temiz) > 26 else "")
        baslik_degisti = True

    st.chat_message("user").markdown(prompt)
    active_messages.append({"role": "user", "content": prompt})
    atmosfer_tepki_guncelle(prompt, kaynak="user")

    prompt_lower = prompt.lower()
    is_sys = any(k in prompt_lower for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"])
    recent = active_messages[-4:]

    with st.chat_message("assistant"):
        with st.spinner("🦄🌸🎀 Niko atölyede düşünüyor..."):
            ans, engine, done = "", "", False
            gem_errors = []
            fallback_note = ""

            try:
                gemini_client, groq_client = get_clients()
            except Exception as err:
                st.error(f"API anahtarları yüklenemedi (Secrets kontrol et): {err}")
                st.stop()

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
                    atmosfer_tepki_guncelle(ans, motor_hatasi=True, kaynak="assistant")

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

            active_messages.append(
                {
                    "role": "assistant",
                    "content": ans,
                    "model_used": engine,
                    "fallback_note": fallback_note,
                }
            )

    st.rerun()
