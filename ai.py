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
    /* Ana sayfa pembe ve beyaz yumuşak geçişli arka plan */
    .stApp {
        background: linear-gradient(135deg, #FFFFFF 0%, #FFE4EE 45%, #FFB6D2 100%);
        background-attachment: fixed;
        color: #4A152C;
    }

    /* Üst bar şeffaflığı */
    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }

    /* Başlık tasarımı */
    h1 {
        color: #B81D5B !important;
        text-shadow: 0 2px 12px rgba(255, 255, 255, 0.9);
        font-weight: 800 !important;
    }

    /* Buzlu cam (Glassmorphism) sohbet baloncukları */
    [data-testid="stChatMessage"] {
        background: rgba(255, 255, 255, 0.58) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border: 1.5px solid rgba(255, 255, 255, 0.9) !important;
        border-radius: 22px !important;
        padding: 14px 18px !important;
        margin-bottom: 12px !important;
        box-shadow: 0 8px 26px rgba(214, 51, 132, 0.12) !important;
    }

    /* Mesaj içindeki metinler */
    [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li {
        color: #4A152C !important;
        font-size: 1.02rem;
    }

    /* Alt sohbet giriş alanı kapsayıcısı */
    [data-testid="stBottom"] > div {
        background: transparent !important;
    }

    /* Sohbet giriş kutusu buzlu cam efekti */
    [data-testid="stChatInput"] {
        background: rgba(255, 255, 255, 0.75) !important;
        backdrop-filter: blur(18px) !important;
        -webkit-backdrop-filter: blur(18px) !important;
        border: 2px solid rgba(255, 255, 255, 0.95) !important;
        border-radius: 26px !important;
        box-shadow: 0 8px 28px rgba(232, 62, 140, 0.18) !important;
    }

    [data-testid="stChatInput"] textarea {
        color: #4A152C !important;
        font-weight: 500 !important;
    }

    [data-testid="stChatInput"] textarea::placeholder {
        color: #B05A7E !important;
    }

    /* Gönder butonu pembe vurgusu */
    [data-testid="stChatInput"] button {
        color: #D63384 !important;
    }

    /* Düşünme (Spinner) alanı buzlu cam kutusu */
    [data-testid="stSpinner"] > div {
        background: rgba(255, 255, 255, 0.72);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1.5px solid rgba(255, 255, 255, 0.95);
        padding: 8px 16px;
        border-radius: 18px;
        color: #B81D5B !important;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        box-shadow: 0 4px 14px rgba(214, 51, 132, 0.1);
    }

    /* Model bilgi etiketi */
    .model-badge {
        font-size: 0.78rem;
        color: #A61952;
        background: rgba(255, 255, 255, 0.85);
        border: 1px solid rgba(255, 182, 210, 0.8);
        padding: 4px 12px;
        border-radius: 12px;
        display: inline-block;
        margin-top: 8px;
        font-weight: 700;
        box-shadow: 0 2px 8px rgba(214, 51, 132, 0.08);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_clients():
    gem = genai.Client(api_key=st.secrets["API_KEY"], http_options={"timeout": 4.0})
    grq = Groq(api_key=st.secrets["GROQ_API_KEY"], timeout=4.0)
    return gem, grq


gemini_client, groq_client = get_clients()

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

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "model_used" in message:
            st.markdown(
                f"<div class='model-badge'>🌸 Aktif Motor: {message['model_used']}</div>",
                unsafe_allow_html=True,
            )

if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    st.chat
