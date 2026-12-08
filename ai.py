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
    .stApp {
        background-color: #FFB6C1;
        color: #000000;
    }
    .stChatInputContainer input {
        background-color: #FFB6C1;
        color: #000000;
    }
    h1 {
        color: #8B0000 !important;
    }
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

# İstemciler
gemini_client = genai.Client(api_key=st.secrets["API_KEY"])
groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# Hızlı model önceliği
GEMINI_FAST_MODELS = ["gemini-2.5-flash-lite", "gemini-3.5-flash-lite"]
GROQ_FAST_MODELS = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]

# Hız odaklı kısa sistem komutu
sistem_komutu = """Sen Niko'sun. TEKNOFEST ve MEB Robot Yarışması'na hazırlanan ortaokul öğrencilerine hızlı, esprili ve net Arduino mantığı öğretirsin.
- Kullanıcıya "patron" de.
- Kısa, öz ve enerjik yaz; uzatma.
- Tam çalışan proje kodu verme; sadece mantık, kısa komut taslağı ve ; {} büyük/küçük harf uyarısı ver.
- "sistem" veya model sorulursa hangi sağlayıcı ve modelin yanıt verdiğini net söyle."""

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "model_used" in message:
            st.markdown(
                f"<div class='model-badge'>⚡ Hızlı Motor: {message['model_used']}</div>",
                unsafe_allow_html=True,
            )

if prompt := st.chat_input("Niko'ya hızlı görev ver..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    lower_prompt = prompt.lower()
    is_system_query = any(k in lower_prompt for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"])

    # Hız için son 6 mesajı bağlam olarak al
    recent_messages = st.session_state.messages[-6:]

    with st.chat_message("assistant"):
        assistant_response = ""
        used_engine = ""
        responded = False

        # 1. ADIM: Gemini Flash-Lite modellerini beklemeden (sleep olmadan) dene
        for g_model in GEMINI_FAST_MODELS:
            if responded:
                break
            try:
                contents = []
                for idx, msg in enumerate(recent_messages):
                    role = "user" if msg["role"] == "user" else "model"
                    text = msg["content"]
                    if idx == len(recent_messages) - 1 and is_system_query:
                        text = f"{prompt}\n[Sistem: Yanıtı Google Gemini ({g_model}) ile verdiğini açıkça yaz.]"
                    contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))

                stream = gemini_client.models.generate_content_stream(
                    model=g_model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=sistem_komutu,
                        temperature=0.7,
                        max_output_tokens=450,
                    ),
                )

                def gem_gen():
                    for chunk in stream:
                        if chunk.text:
                            yield chunk.text

                assistant_response = st.write_stream(gem_gen())
                if assistant_response:
                    used_engine = f"Gemini ({g_model})"
                    responded = True
            except Exception:
                continue

        # 2. ADIM: Gemini yavaşsa veya kotaya takıldıysa beklemeden Groq'a geç
        if not responded:
            for q_model in GROQ_FAST_MODELS:
                if responded:
                    break
                try:
                    groq_msgs = [{"role": "system", "content": sistem_komutu}]
                    for idx, msg in enumerate(recent_messages):
                        content = msg["content"]
                        if idx == len(recent_messages) - 1 and is_system_query:
                            content = f"{prompt}\n[Sistem: Yanıtı Groq ({q_model}) ile verdiğini açıkça yaz.]"
                        groq_msgs.append({"role": msg["role"], "content": content})

                    groq_stream = groq_client.chat.completions.create(
                        model=q_model,
                        messages=groq_msgs,
                        stream=True,
                        temperature=0.7,
                        max_tokens=450,
                    )

                    def groq_gen():
                        for chunk in groq_stream:
                            delta = chunk.choices[0].delta.content
                            if delta:
                                yield delta

                    assistant_response = st.write_stream(groq_gen())
                    if assistant_response:
                        used_engine = f"Groq ({q_model})"
                        responded = True
                except Exception:
                    continue

        if not responded:
            assistant_response = "Patron hatlar anlık yoğun, 2 saniye sonra tekrar yaz!"
            st.warning(assistant_response)
            used_engine = "Beklemede"

        if is_system_query and used_engine not in assistant_response and responded:
            note = f"\n\n*Sistem:* Şu an **`{used_engine}`** aktif."
            st.markdown(note)
            assistant_response += note

        st.markdown(
            f"<div class='model-badge'>⚡ Hızlı Motor: {used_engine}</div>",
            unsafe_allow_html=True,
        )
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": assistant_response,
                "model_used": used_engine,
            }
        )
