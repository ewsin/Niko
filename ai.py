from google import genai
from google.genai import types
from groq import Groq
import streamlit as st

# Sayfa tasarımı
st.set_page_config(page_title="Niko", page_icon="🦄")
st.title("🦄 Niko:ALLSTAR")

st.markdown(
    """
    <style>
    /* Ana sayfa arka plan rengi */
    .stApp {
        background-color: #FFB6C1;
        color: #000000;
    }
    /* Sohbet giriş çubuğunun arka planı */
    .stChatInputContainer input {
        background-color: #FFB6C1;
        color: #000000;
    }
    /* Başlık rengi */
    h1 {
        color: #8B0000 !important;
    }
    /* Model bilgi etiketi */
    .model-badge {
        font-size: 0.8rem;
        color: #222222;
        background-color: rgba(255, 255, 255, 0.75);
        padding: 3px 10px;
        border-radius: 6px;
        display: inline-block;
        margin-top: 6px;
        font-weight: bold;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# İstemcileri (Client) Tanımlama
gemini_client = genai.Client(api_key=st.secrets["API_KEY"])
groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# Model Tanımları
GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_GROQ_MODELS = [
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
]


def get_groq_models() -> list[str]:
    """Groq hesabında erişilebilir modelleri dinamik olarak listeler."""
    discovered = []
    try:
        models_resp = groq_client.models.list()
        for m in getattr(models_resp, "data", []):
            model_id = getattr(m, "id", None)
            if model_id:
                discovered.append(model_id)
    except Exception:
        pass

    # Önce hızlı/yaygın modelleri öne koy, sonra keşfedilen diğerlerini ekle
    ordered = []
    for preferred in FALLBACK_GROQ_MODELS:
        if preferred in discovered and preferred not in ordered:
            ordered.append(preferred)
    for m_id in discovered:
        if m_id not in ordered:
            ordered.append(m_id)
    for fallback in FALLBACK_GROQ_MODELS:
        if fallback not in ordered:
            ordered.append(fallback)
    return ordered


# Sistem komutu
sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino ve robotik öğreten enerjik, esprili ve bilge bir atölye asistanısın.

KİMLİK VE KURALLAR:
- Kullanıcıya hitap ederken "patron" de.
- ASLA önceki cevapları tekrarlama; her soruya o anki mesaja özel, farklı ve akıcı bir yanıt üret.
- ASLA baştan sona tam çalışan proje kodu (setup ve loop blokları) verme; mantığı öğret, kısa komut taslakları göster.
- Noktalı virgül (;), süslü parantez ({}) ve büyük/küçük harf hatalarına dikkat çek.

SİSTEM VE MODEL BİLGİSİ KURALI:
- Kullanıcı "sistem", "hangi sistem", "hangi model" veya "nereden alıyorsun" diye sorarsa; o an hangi sağlayıcıdan (Google Gemini veya Groq) ve hangi modelden yanıt verdiğini açıkça söyle."""

# Mesaj geçmişini başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []

# Eski mesajları ve kullanılan model etiketlerini ekranda göster
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "model_used" in message:
            st.markdown(
                f"<div class='model-badge'>⚡ Aktif Motor: {message['model_used']}</div>",
                unsafe_allow_html=True,
            )

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    lower_prompt = prompt.lower()
    is_system_query = any(k in lower_prompt for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"])

    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            assistant_response = ""
            used_engine = ""
            gemini_success = False

            # 1. ADIM: Önce Google Gemini (3.5-flash-lite) dene
            try:
                effective_prompt = prompt
                if is_system_query:
                    effective_prompt = (
                        f"{prompt}\n\n[Sistem Notu: Bu yanıtı şu an Google Gemini API üzerinden "
                        f"({GEMINI_MODEL}) verdiğini açıkça belirt.]"
                    )

                contents = []
                for idx, msg in enumerate(st.session_state.messages):
                    role = "user" if msg["role"] == "user" else "model"
                    text_to_send = effective_prompt if idx == len(st.session_state.messages) - 1 else msg["content"]
                    contents.append(
                        types.Content(
                            role=role,
                            parts=[types.Part.from_text(text=text_to_send)],
                        )
                    )

                response_stream = gemini_client.models.generate_content_stream(
                    model=GEMINI_MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=sistem_komutu,
                        temperature=0.85,
                    ),
                )

                collected_chunks = []
                for chunk in response_stream:
                    if chunk.text:
                        collected_chunks.append(chunk.text)

                if collected_chunks:
                    full_gem_text = "".join(collected_chunks)
                    assistant_response = st.write_stream(iter(collected_chunks))
                    if not assistant_response:
                        assistant_response = full_gem_text
                    used_engine = f"Google Gemini ({GEMINI_MODEL})"
                    gemini_success = True
                else:
                    gemini_success = False

            except Exception:
                gemini_success = False

            # 2. ADIM: Gemini kotası dolduysa veya hata verdiyse Groq modellerini dinamik çekip dene
            if not gemini_success:
                groq_success = False
                errors_log = []
                candidate_models = get_groq_models()

                for g_model in candidate_models:
                    try:
                        groq_messages = [{"role": "system", "content": sistem_komutu}]
                        for idx, msg in enumerate(st.session_state.messages):
                            content_text = msg["content"]
                            if idx == len(st.session_state.messages) - 1 and is_system_query:
                                content_text = (
                                    f"{prompt}\n\n[Sistem Notu: Gemini kotası dolu olduğu için bu yanıtı şu an "
                                    f"Groq API üzerinden ({g_model}) verdiğini açıkça belirt.]"
                                )
                            groq_messages.append({"role": msg["role"], "content": content_text})

                        groq_stream = groq_client.chat.completions.create(
                            model=g_model,
                            messages=groq_messages,
                            stream=True,
                            temperature=0.85,
                        )

                        groq_chunks = []
                        for chunk in groq_stream:
                            delta = chunk.choices[0].delta.content
                            if delta:
                                groq_chunks.append(delta)

                        if groq_chunks:
                            full_groq_text = "".join(groq_chunks)
                            assistant_response = st.write_stream(iter(groq_chunks))
                            if not assistant_response:
                                assistant_response = full_groq_text
                            used_engine = f"Groq ({g_model}) [Yedek Devrede]"
                            groq_success = True
                            break

                    except Exception as groq_err:
                        errors_log.append(f"{g_model}: {groq_err}")
                        continue

                if not groq_success:
                    detail_text = " | ".join(errors_log[:2]) if errors_log else "Groq yanıt vermedi."
                    assistant_response = (
                        "Patron Gemini kotasına takıldık ve yedek Groq modellerine bağlanırken bir sorun oluştu. "
                        f"Kısa süre sonra tekrar dene! (Detay: {detail_text})"
                    )
                    st.error(assistant_response)
                    used_engine = "Bağlantı Bekleniyor"

            # "sistem" sorulduysa kullanılan motoru metinde de garanti altına al
            if is_system_query and used_engine not in assistant_response and "Bağlantı" not in used_engine:
                extra_note = f"\n\n*Sistem Bilgisi:* Bu yanıt şu an **`{used_engine}`** üzerinden üretildi."
                st.markdown(extra_note)
                assistant_response += extra_note

            # Alt rozet ve geçmiş kaydı
            st.markdown(
                f"<div class='model-badge'>⚡ Aktif Motor: {used_engine}</div>",
                unsafe_allow_html=True,
            )
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": assistant_response,
                    "model_used": used_engine,
                }
            )
