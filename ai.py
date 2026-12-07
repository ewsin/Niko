from google import genai
from google.genai import types
import streamlit as st
import time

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
    /* Sohbet giriş çubuğunun (chat input) arka planı */
    .stChatInputContainer input {
        background-color: #FFB6C1;
        color: #000000;
    }
    /* Başlık rengini özelleştirme */
    h1 {
        color: #8B0000 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Yeni SDK ile İstemci (Client) Tanımlama
client = genai.Client(api_key=st.secrets["API_KEY"])

# Optimize edilmiş sistem komutu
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

    # Gemini'den yanıt alma ve 503/429 korumalı akıllı akış
    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            response_stream = None
            success = False
            max_retries = 4  # Deneme sayısını 4'e çıkardık
            
            # Streamlit geçmişini SDK'nın beklediği formata dönüştür
            chat_history = []
            for msg in st.session_state.messages[:-1]:
                role = "user" if msg["role"] == "user" else "model"
                chat_history.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=msg["content"])],
                    )
                )

            for attempt in range(max_retries):
                try:
                    chat = client.chats.create(
                        model="gemini-3.5-flash-lite",
                        history=chat_history,
                        config=types.GenerateContentConfig(
                            system_instruction=sistem_komutu
                        ),
                    )
                    response_stream = chat.send_message_stream(prompt)
                    success = True
                    break
                except Exception as e:
                    error_str = str(e)
                    
                    # 503 (Yoğunluk) veya 429 (Kota) hatası durumunda bekle
                    if ("503" in error_str or "429" in error_str) and attempt < max_retries - 1:
                        wait_time = 3 * (attempt + 1)  # Kademeli kısa beklemeler (3s, 6s, 9s...)
                        st.warning(f"Sunucularda yoğunluk var (503). Niko {wait_time} saniye bekleyip tekrar deniyor patron...")
                        time.sleep(wait_time)
                        continue
                    else:
                        if "503" in error_str:
                            st.error("Sunucular şu an çok yoğun (503). Lütfen 10-15 saniye bekleyip tekrar mesaj gönder patron!")
                        elif "429" in error_str:
                            st.error("Kota sınırına ulaşıldı (429). Lütfen biraz bekleyip tekrar dene patron!")
                        else:
                            st.error(f"Bir hata oluştu: {e}")
                        break

            # Başarılı olursa kelime kelime akıtarak yazdır
            if success and response_stream:
                try:
                    def stream_data():
                        full_text = ""
                        for chunk in response_stream:
                            if chunk.text:
                                full_text += chunk.text
                                yield chunk.text

                    assistant_response = st.write_stream(stream_data())

                    # Asistan yanıtının tamamını hafızaya kaydet
                    st.session_state.messages.append(
                        {"role": "assistant", "content": assistant_response}
                    )
                except Exception as e:
                    st.error(f"Yazdırma sırasında bir hata oluştu: {e}")
