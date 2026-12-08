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

# İstemcileri (Client) Tanımlama (Hızlı zaman aşımı ile gecikme önlendi)
gemini_client = genai.Client(
    api_key=st.secrets["API_KEY"],
    http_options={"timeout": 5.0},
)
groq_client = Groq(
    api_key=st.secrets["GROQ_API_KEY"],
    timeout=5.0,
)

# Model Tanımları
GEMINI_MODEL = "gemini-3.5-flash-lite"
GROQ_MODELS = [
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "gemma2-9b-it",
]

# Hız odaklı sistem komutu
sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino ve robotik öğreten enerjik, esprili ve bilge bir atölye asistanısın.

KİMLİK VE KURALLAR:
- Kullanıcıya hitap ederken "patron" de.
- Kısa, öz ve hızlı cevap ver; gereksiz uzatma yapma.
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

    # Hız için tüm geçmiş yerine son 4 mesajı gönder
    recent_messages = st.session_state.messages[-4:]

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
                for idx, msg in enumerate(recent_messages):
                    role = "user" if msg["role"] == "user" else "model"
                    text_to_send = effective_prompt if idx == len(recent_messages) - 1 else msg["content"]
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
                        temperature=0.75,
                        max_output_tokens=400,
                    ),
                )

                def gemini_stream():
                    for chunk in response_stream:
                        if chunk.text:
                            yield chunk.text

                assistant_response = st.write_stream(gemini_stream())
                used_engine = f"Google Gemini ({GEMINI_MODEL})"
                gemini_success = True

            except Exception:
                gemini_success = False

            # 2. ADIM: Gemini kotası/hatası veya gecikmesi varsa Groq modellerini sırayla dene
            if not gemini_success:
                groq_success = False
                last_groq_err = ""

                for g_model in GROQ_MODELS:
                    try:
                        groq_messages = [{"role": "system", "content": sistem_komutu}]
                        for idx, msg in enumerate(recent_messages):
                            content_text = msg["content"]
                            if idx == len(recent_messages) - 1 and is_system_query:
                                content_text = (
                                    f"{prompt}\n\n[Sistem Notu: Gemini kotası dolu olduğu için bu yanıtı şu an "
                                    f"Groq API üzerinden ({g_model}) verdiğini açıkça belirt.]"
                                )
                            groq_messages.append({"role": msg["role"], "content": content_text})

                        groq_stream = groq_client.chat.completions.create(
                            model=g_model,
                            messages=groq_messages,
                            stream=True,
                            temperature=0.75,
                            max_tokens=400,
                        )

                        def stream_groq():
                            for chunk in groq_stream:
                                delta = chunk.choices[0].delta.content
                                if delta:
                                    yield delta

                        assistant_response = st.write_stream(stream_groq())
                        used_engine = f"Groq ({g_model}) [Yedek Devrede]"
                        groq_success = True
                        break

                    except Exception as groq_err:
                        last_groq_err = str(groq_err)
                        continue

                if not groq_success:
                    assistant_response = (
                        "Patron Gemini kotasına takıldık ve yedek Groq modellerine bağlanırken bir sorun oluştu. "
                        f"Kısa süre sonra tekrar dene! (Detay: {last_groq_err})"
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
