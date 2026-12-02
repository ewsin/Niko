from google import genai
from google.genai import types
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

# Yeni SDK ile İstemci (Client) Tanımlama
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

# Mesaj geçmişini başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sayfa yenilendiğinde eski mesajları ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    # Kullanıcı mesajını ekrana bas ve hafızaya kaydet
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Gemini'den yanıt alma (Her mesajda taze bir chat oturumu açıp geçmişi aktarıyoruz)
    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            try:
                # Streamlit geçmişini SDK'nın beklediği formata dönüştür
                chat_history = []
                for msg in st.session_state.messages[:-1]:  # Son mesaj hariç geçmiş
                    role = "user" if msg["role"] == "user" else "model"
                    chat_history.append(
                        types.Content(
                            role=role,
                            parts=[types.Part.from_text(text=msg["content"])],
                        )
                    )

                # Yeni bir chat oturumu başlat ve önceki geçmişi yükle
                chat = client.chats.create(
                    model="gemini-3.5-flash-lite",  # veya kullandığınız model adı
                    history=chat_history,
                    config=types.GenerateContentConfig(
                        system_instruction=sistem_komutu
                    ),
                )

                response = chat.send_message(prompt)
                st.markdown(response.text)
                
                # Asistan yanıtını hafızaya kaydet
                st.session_state.messages.append(
                    {"role": "assistant", "content": response.text}
                )
            except Exception as e:
                st.error(f"Bir hata oluştu: {e}")
