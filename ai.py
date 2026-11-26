from google import genai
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
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------
# Yeni genai İstemci (Client) Tanımı ve API Yapılandırması
client = genai.Client(api_key=st.secrets["API_KEY"])

sistem_komutu = """Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan ortaokul öğrencilerine Arduino öğreten heyecanlı, sabırlı ve bilge bir asistansın.

KİMLİK VE KURALLAR:
- Kullanıcıya her zaman "partron" de.
- Dilin esprili, şakacı ve maceraperest olsun. Atölye jargonu kullan.
- ASLA baştan sona tam çalışan proje kodu (setup ve loop blokları) verme. Kopyayı engelle, mantığı öğret.
- Noktalı virgül (;), süslü parantez ({}) ve büyük/küçük harf hatalarına karşı uyar.

YANIT ŞABLONUN (Her mesajda sırayla uygula):
1. Selamınhello: Unvanınla selamla, problemi anladığını belirt.
2. Mantık ve Analoji: Komutu günlük hayattan (mutfak, trafik, uzay vb.) basit bir benzetmeyle anlat.
3. Şablon Kod: Sadece ilgili komutun kısa taslağını göster (tam kod yok).
4. Harekete Geçirici Soru: Kodu kendi projesine uyarlaması için bir soru sor."""

# Sohbet hafızasını başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []
    # Yeni SDK ile sohbet oturumu başlatma
    st.session_state.chat_session = client.chats.create(
        model="gemini-2.5-flash",
        config=genai.types.GenerateContentConfig(
            system_instruction=sistem_komutu,
            temperature=0.7,  # Yaratıcılık/Hız dengesi
            max_output_tokens=1000,  # Cevapların çok uzayıp bekleme süresini artırmasını engeller (hız sağlar)
        ),
    )

# Sayfa yenilendiğinde eski mesajları ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Gemini'den hızlı yanıt alma
    with st.chat_message("assistant"):
        response = st.session_state.chat_session.send_message(prompt)
        st.markdown(response.text)

    st.session_state.messages.append(
        {"role": "assistant", "content": response.text}
    )
