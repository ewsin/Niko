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
groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"], timeout=6.0)

# Hızlı model önceliği
GEMINI_FAST_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
GROQ_FAST_MODELS = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]

# Kısa ve hızlı sistem komutu
sistem_komutu = """Sen Niko'sun. TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere hızlı, esprili ve net Arduino mantığı öğretirsin.
- Kullanıcıya "patron" de.
- Kısa, öz ve enerjik yaz; lafı uzatma.
- Tam çalışan proje kodu verme; sadece mantık, kısa komut taslağı ve ; {} büyük/küçük harf uyarısı ver.
- "sistem" veya model sorulursa hangi sağlayıcı ve modelin yanıt verdiğini net söyle."""

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "model_used" in message:
            st.markdown(
                f"<div class='model-badge'>⚡ Aktif Motor: {message['model_used']}</div>",
                unsafe_allow_html=True,
            )

if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    lower_prompt = prompt.lower()
    is_system_query = any(k in lower_prompt for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"])

    # Hız için son 4 mesajı bağlam olarak tut
    recent_messages = st.session_state.messages[-4:]

    with st.chat_message("assistant"):
        assistant_response = ""
        used_engine = ""
        responded = False

        # Spinner yazısını koruyoruz, akış başladığı an yazı ekrana akar
        with st.spinner("Niko atölyede düşünüyor..."):
            # 1. ADIM: Gemini Flash-Lite modellerini beklemeden dene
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
                        contents.append(types.Content(role=role, parts=
