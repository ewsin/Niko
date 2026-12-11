import base64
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
    gem = genai.Client(api_key=gem_key)
    grq = Groq(api_key=grq_key, timeout=15.0)
    return gem, grq


PREFERRED_GEMINI = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
]
BAD_GEMINI_KEYWORDS = ["embed", "imagen", "veo", "tts", "audio", "live", "aqa"]

PREFERRED_GROQ_TEXT = [
    "llama-3.1-8b-instant",
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen/qwen3-32b",
]
PREFERRED_GROQ_VISION = [
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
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


def get_active_groq_models(client: Groq, has_image: bool = False) -> list[str]:
    if has_image:
        return list(PREFERRED_GROQ_VISION)
    try:
        resp = client.models.list()
        live_models = []
        for item in getattr(resp, "data", []) or []:
            mid = getattr(item, "id", "")
            if mid and not any(b in mid.lower() for b in BAD_GROQ_KEYWORDS):
                live_models.append(mid)
        if live_models:
            ordered = [m for m in PREFERRED_GROQ_TEXT if m in live_models]
            others = [m for m in live_models if m not in ordered]
            return ordered + others
    except Exception:
        pass
    return list(PREFERRED_GROQ_TEXT)


def gemini_hata_ozeti(hata: str) -> str:
    low = hata.lower()
    if "429" in low or "quota" in low or "resource_exhausted" in low:
        return "429 (Kota/Hız limiti doldu)"
    if "404" in low or "not_found" in low:
        return "404 (Model bulunamadı)"
    if "401" in low or "403" in low or "api_key" in low or "api key" in low or "permission" in low:
        return "API Anahtarı geçersiz veya Imagen izni yok"
    if "503" in low or "overloaded" in low or "unavailable" in low:
        return "503 (Sunucu yoğun)"
    return hata[:70]


sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino öğreten hızlı, esprili ve atik bir atölye asistanısın.
KİMLİK VE KURALLAR:
- Kullanıcıya "patron" de.
- Çok düşünme, lafı uzatma; net, esprili ve hızlı cevap ver.
- Tam çalışan proje kodu (setup ve loop blokları) verme; mantığı öğret, kısa komut taslağı göster.
- Fotoğraf gönderilirse devredeki kablo/pin bağlantılarını veya ekrandaki sözdizimi hatalarını inceleyip net şekilde açıkla.
- Noktalı virgül (;), süslü parantez ({}) ve büyük/küçük harf hatalarına dikkat çek.
- "sistem", "hangi sistem", "hangi model" veya "nereden alıyorsun" denirse hangi sağlayıcı ve modelden yanıt verdiğini açıkça söyle."""


if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

if "image_mode" not in st.session_state:
    st.session_state.image_mode = False


def yeni_sohbet():
    cid = str(uuid.uuid4())[:8]
    st.session_state.chats[cid] = {"title": "Yeni Sohbet", "messages": []}
    st.session_state.active_id = cid
    st.session_state.uploader_key += 1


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
    st.markdown("#### 🎨 Görsel Üretim Modu")
    st.session_state.image_mode = st.toggle(
        "🎨 Sadece Görsel Çiz (Imagen)",
        value=st.session_state.image_mode,
        help="Açık olduğunda Niko her yazdığını resme dönüştürür!"
    )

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
    [data-testid="stFileUploader"] { background: rgba(255,255,255,0.68); border: 1.5px dashed #E86A9C; border-radius: 18px; padding: 8px 14px; margin-bottom: 8px; }
    [data-testid="stFileUploader"] label { color: #A61952 !important; font-weight: 700 !important; }
    [data-testid="stBottom"] > div { background: transparent !important; }
    [data-testid="stChatInput"] { background: rgba(255,255,255,0.88) !important; border: 2px solid rgba(255,255,255,0.95) !important; border-radius: 26px !important; box-shadow: 0 6px 22px rgba(232,62,140,0.16) !important; }
    [data-testid="stChatInput"] textarea { color: #4A152C !important; font-weight: 500 !important; }
    [data-testid="stChatInput"] textarea::placeholder { color: #B05A7E !important; }
    [data-testid="stChatInput"] button { color: #D63384 !important; }
    [data-testid="stSpinner"] > div { background: rgba(255,255,255,0.85); border: 1.5px solid rgba(255,255,255,0.95); padding: 8px 16px; border-radius: 18px; color: #B81D5B !important; font-weight: 600; display: inline-flex; align-items: center; }
    .model-badge { font-size: 0.78rem; color: #A61952; background: rgba(255,255,255,0.9); border: 1px solid rgba(255,182,210,0.8); padding: 4px 12px; border-radius: 12px; display: inline-block; margin-top: 8px; font-weight: 700; }
    .fallback-note { font-size: 0.74rem; color: #7A2E4D; background: rgba(255, 240, 245, 0.85); border-left: 3px solid #D63384; padding: 5px 10px; border-radius: 8px; margin-top: 6px; }
    .effect-layer { position: fixed; inset: 0; width: 100vw; height: 100vh; pointer-events: none; overflow: hidden; z-index: 0; }
    .rain-item { position: absolute; top: -10vh; opacity: 0.85; user-select: none; will-change: transform; animation: fallDown linear infinite; }
    .snow-item { color: #FFFFFF; text-shadow: 0 0 6px rgba(255,182,210,0.9); animation-name: snowFall; }
    .meteor-item { position: absolute; top: -140px; width: 3px; border-radius: 999px; background: linear-gradient(to bottom, rgba(255,255,255,0), rgba(255,105,180,0.85), #FFFFFF); will-change: transform; animation: meteorFall linear infinite; }
    @keyframes fallDown { 0% { transform: translateY(-10vh) rotate(0deg); opacity: 0; } 10% { opacity: 0.9; } 90% { opacity: 0.85; } 100% { transform: translateY(115vh) rotate(360deg); opacity: 0; } }
    @keyframes snowFall { 0% { transform: translate3d(0,-10vh,0) rotate(0deg); opacity: 0; } 10% { opacity: 0.95; } 50% { transform: translate3d(20px,55vh,0) rotate(180deg); } 100% { transform: translate3d(-15px,115vh,0) rotate(360deg); opacity: 0; } }
    @keyframes meteorFall { 0% { transform: translate3d(0,-140px,0) rotate(25deg); opacity: 0; } 10% { opacity: 1; } 85% { opacity: 0.9; } 100% { transform: translate3d(-45vw,120vh,0) rotate(25deg); opacity: 0; } }
    </style>
    """,
    unsafe_allow_html=True,
)

efekt_html = efekt_html_uret(st.session_state.bg_effect)
if efekt_html:
    st.markdown(efekt_html, unsafe_allow_html=True)

active_chat = st.session_state.chats[st.session_state.active_id]
active_messages = active_chat["messages"]

st.title("🦄 Niko:ALLSTAR")

if not active_messages:
    st.markdown(
        """
        <div style="background:rgba(255,255,255,0.68);border:1.5px solid rgba(255,255,255,0.95);border-radius:22px;padding:22px;margin:16px 0;box-shadow:0 6px 20px rgba(214,51,132,0.09);">
            <h3 style="color:#B81D5B;margin-top:0;">Selam patron! Atölye hazır. 🛠️</h3>
            <p style="color:#4A152C;margin-bottom:0;">Arduino, sensörler veya kod mantığı hakkında soru sorabilir; fotoğraf yükleyebilir veya <b>bana devre/robot görseli çizdirebilirsin!</b> 🎨🤖</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

for msg in active_messages:
    with st.chat_message(msg["role"]):
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], width=260)
        st.markdown(msg["content"])
        if msg.get("generated_image_bytes"):
            st.image(msg["generated_image_bytes"], caption="Niko Tarafından Çizildi 🎨✨", use_container_width=True)
        if msg["role"] == "assistant" and "model_used" in msg:
            st.markdown(
                f"<div class='model-badge'>🌸 Aktif Motor: {msg['model_used']}</div>",
                unsafe_allow_html=True,
            )
            if msg.get("fallback_note"):
                st.markdown(
                    f"<div class='fallback-note'>ℹ️ Bilgi/Durum: {msg['fallback_note']}</div>",
                    unsafe_allow_html=True,
                )

# --- FOTOĞRAF YÜKLEME ALANI ---
uploaded_file = st.file_uploader(
    "📸 İncelemem İçin Fotoğraf Ekle (İsteğe Bağlı)",
    type=["png", "jpg", "jpeg", "webp"],
    key=f"img_up_{st.session_state.uploader_key}",
)
if uploaded_file is not None:
    st.image(uploaded_file, caption="Gönderilmeye hazır fotoğraf", width=180)

if prompt := st.chat_input("Niko'ya bir görev ver, soru sor veya 'bana bir robot çiz' de..."):
    baslik_degisti = False
    if active_chat["title"] == "Yeni Sohbet":
        temiz = prompt.strip().replace("\n", " ")
        active_chat["title"] = temiz[:26] + ("..." if len(temiz) > 26 else "")
        baslik_degisti = True

    img_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
    img_mime = (uploaded_file.type or "image/jpeg") if uploaded_file is not None else None

    with st.chat_message("user"):
        if img_bytes:
            st.image(img_bytes, width=260)
        st.markdown(prompt)

    user_entry = {"role": "user", "content": prompt}
    if img_bytes:
        user_entry["image_bytes"] = img_bytes
        user_entry["image_mime"] = img_mime
    active_messages.append(user_entry)

    # Görsel üretim algılama
    image_keywords = ["çiz", "resmini", "görsel", "tasarla", "fotoğraf oluştur", "resim çiz", "draw", "generate image", "create a picture", "picture of", "illustration", "şema çiz", "breadboard çiz", "robot çiz", "devre resmi", "çizim yap"]
    prompt_lower = prompt.lower()
    is_image_request = st.session_state.image_mode or (
        any(k in prompt_lower for k in image_keywords) and not any(k in prompt_lower for k in ["bu resim", "görselde ne", "hatayı bul", "incele", "analiz et", "bak"])
    )

    with st.chat_message("assistant"):
        with st.spinner("🦄🌸🎀 Niko atölyede çiziyor..." if is_image_request else "🦄🌸🎀 Niko atölyede düşünüyor..."):
            ans, engine, gem_ok = "", "", False
            gem_errors = []
            fallback_note = ""
            gen_img_bytes = None

            try:
                gemini_client, groq_client = get_clients()
            except Exception as err:
                st.error(f"API anahtarları yüklenemedi (Secrets kontrol et): {err}")
                st.stop()

            if is_image_request:
                # --- GÖRSEL ÜRETİM (IMAGEN 3) ---
                try:
                    # Niko'nun atölye ruhuyla promptu zenginleştirelim
                    enhanced_prompt = (
                        f"{prompt}. High quality, detailed visual, educational robotics workshop style, "
                        f"Arduino, electronics, breadboard, wires, TEKNOFEST robot prototyping aesthetic, clear view."
                    )
                    st.write("🎨 Görsel hazırlanıyor, fırçalar çalışıyor patron...")
                    
                    response = gemini_client.models.generate_images(
                        model="imagen-3.0-generate-002",
                        prompt=enhanced_prompt,
                        config=types.GenerateImagesConfig(
                            number_of_images=1,
                            aspect_ratio="1:1",
                            output_mime_type="image/jpeg"
                        )
                    )
                    img_obj = response.generated_images[0].image
                    if hasattr(img_obj, "image_bytes"):
                        gen_img_bytes = img_obj.image_bytes
                    elif hasattr(img_obj, "bytes"):
                        gen_img_bytes = img_obj.bytes
                    else:
                        gen_img_bytes = img_obj

                    ans = f"Tamamdır patron! İstediğin **'{prompt}'** görselini atölyede çizdim! 🎨✨ Bak bakalım nasıl olmuş:"
                    st.image(gen_img_bytes, caption="Niko Tarafından Çizildi 🎨✨", use_container_width=True)
                    engine = "Google Imagen 3 (imagen-3.0-generate-002)"
                    gem_ok = True
                except Exception as img_err:
                    gem_errors.append(f"Imagen: {gemini_hata_ozeti(str(img_err))}")
                    fallback_note = f"Imagen 3 çizim hatası: {gemini_hata_ozeti(str(img_err))}"
                    is_image_request = False # Metin modeline düş

            if not gem_ok:
                # --- NORMAL METİN / ARDUINO / CEVAP MOTORU ---
                is_sys = any(k in prompt.lower() for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"])
                recent = active_messages[-4:]

                for gm in get_active_gemini_models(gemini_client):
                    if gem_ok:
                        break
                    try:
                        ep = (
                            f"{prompt}\n\n[Sistem Notu: Bu yanıtı Google Gemini ({gm}) üzerinden verdiğini açıkça yaz.]"
                            if is_sys
                            else prompt
                        )
                        contents = []
                        for i, m in enumerate(recent):
                            role = "user" if m["role"] == "user" else "model"
                            txt = ep if i == len(recent) - 1 else m["content"]
                            parts = []
                            if m.get("image_bytes"):
                                parts.append(
                                    types.Part.from_bytes(
                                        data=m["image_bytes"],
                                        mime_type=m.get("image_mime", "image/jpeg"),
                                    )
                                )
                            parts.append(types.Part.from_text(text=txt))
                            contents.append(types.Content(role=role, parts=parts))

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
                            gem_ok = True
                    except Exception as gem_err:
                        gem_errors.append(f"{gm}: {gemini_hata_ozeti(str(gem_err))}")
                        continue

                if not gem_ok:
                    fallback_note = " | ".join(gem_errors) if gem_errors else "Gemini yanıt vermedi"
                    grq_ok, last_err = False, ""
                    has_img = img_bytes is not None

                    for gm in get_active_groq_models(groq_client, has_image=has_img):
                        try:
                            g_msgs = [{"role": "system", "content": sistem_komutu}]
                            for i, m in enumerate(recent):
                                txt = (
                                    f"{prompt}\n\n[Sistem Notu: Gemini kotası dolu olduğu için yanıtı Groq ({gm}) üzerinden verdiğini açıkça yaz.]"
                                    if (i == len(recent) - 1 and is_sys)
                                    else m["content"]
                                )
                                if i == len(recent) - 1 and has_img:
                                    b64_str = base64.b64encode(img_bytes).decode("utf-8")
                                    data_url = f"data:{img_mime};base64,{b64_str}"
                                    g_msgs.append(
                                        {
                                            "role": "user",
                                            "content": [
                                                {"type": "text", "text": txt},
                                                {"type": "image_url", "image_url": {"url": data_url}},
                                            ],
                                        }
                                    )
                                else:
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
                                grq_ok = True
                                break
                        except Exception as e:
                            last_err = str(e)

                    if not grq_ok:
                        ans = f"Patron şu an yedek Groq hattına bağlanamadık. (Detay: {last_err or 'Geçersiz anahtar'})"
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
                    f"<div class='fallback-note'>ℹ️ Bilgi/Durum: {fallback_note}</div>",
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

    if img_bytes is not None:
        st.session_state.uploader_key += 1
        st.rerun()
    elif baslik_degisti:
        st.rerun()

# --- KOD SONU ---
