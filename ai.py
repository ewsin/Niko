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

# Yeni SDK ile İstemci (Client) Tanımlamafrom google import genai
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
    /* Model bilgi etiketi */
    .model-badge {
        font-size: 0.8rem;
        color: #555555;
        background-color: rgba(255, 255, 255, 0.5);
        padding: 2px 8px;
        border-radius: 4px;
        display: inline-block;
        margin-top: 5px;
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

# Mesaj geçmişini başlatma (Artık model bilgisini de saklıyoruz)
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sayfa yenilendiğinde eski mesajları ve model bilgilerini ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "model_used" in message and message["role"] == "assistant":
            st.markdown(f"<div class='model-badge'>🤖 Yanıt Veren Model: {message['model_used']}</div>", unsafe_allow_html=True)

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    # Kullanıcı mesajını ekrana bas ve hafızaya kaydet
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Gemini'den yanıt alma ve model takibi
    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            response_stream = None
            success = False
            used_model = ""
            
            # Öncelikli model sırası (Yoğunlukta yedek modele geçer)
            models_to_try = ["gemini-3.5-flash-lite", "gemini-1.5-flash"]
            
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

            # Model deneme döngüsü
            for model_name in models_to_try:
                if success:
                    break
                for attempt in range(3):
                    try:
                        chat = client.chats.create(
                            model=model_name,
                            history=chat_history,
                            config=types.GenerateContentConfig(
                                system_instruction=sistem_komutu
                            ),
                        )
                        response_stream = chat.send_message_stream(prompt)
                        success = True
                        used_model = model_name  # Hangi modelin yanıt verdiğini yakalıyoruz
                        break
                    except Exception as e:
                        error_str = str(e)
                        if "503" in error_str or "429" in error_str:
                            time.sleep(1.5 * (attempt + 1))
                            continue
                        else:
                            break

            # Başarılı olursa kelime kelime daktilo efektiyle yazdır
            if success and response_stream:
                try:
                    def stream_data():
                        full_text = ""
                        for chunk in response_stream:
                            if chunk.text:
                                full_text += chunk.text
                                yield chunk.text

                    assistant_response = st.write_stream(stream_data())
                    
                    # Hangi modelden geldiğini gösteren rozeti ekrana bas
                    st.markdown(f"<div class='model-badge'>🤖 Yanıt Veren Model: {used_model}</div>", unsafe_allow_html=True)

                    # Asistan yanıtını ve kullanılan modeli hafızaya kaydet
                    st.session_state.messages.append(
                        {
                            "role": "assistant", 
                            "content": assistant_response,
                            "model_used": used_model
                        }
                    )
                except Exception as e:
                    fallback_msg = "Patron atölyede elektrikler anlık gidip geldi ama hallettim! Ne diyorduk?"
                    st.markdown(fallback_msg)
                    st.markdown(f"<div class='model-badge'>🤖 Yanıt Veren Model: Yedek Sistem</div>", unsafe_allow_html=True)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": fallback_msg, "model_used": "Yedek Sistem"}
                    )
            else:
                safe_msg = "Patron atölye şu an çok yoğun. Lütfen 5 saniye sonra tekrar dene, buradayım!"
                st.warning(safe_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": safe_msg, "model_used": "Bilinmiyor"}
                )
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

    # Gemini'den yanıt alma, 503 ve 429 hatalarına karşı sıfır hata toleranslı yapı
    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            response_stream = None
            success = False
            
            # Kullanılacak modeller listesi (Ana model yoğun olursa yedek modele otomatik geçer)
            models_to_try = ["gemini-3.5-flash-lite", "gemini-1.5-flash"]
            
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

            # Modeller ve deneme hakları üzerinden kusursuz döngü
            for model_name in models_to_try:
                if success:
                    break
                for attempt in range(3): # Her model için 3 kez şans
                    try:
                        chat = client.chats.create(
                            model=model_name,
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
                        # 503 veya 429 hatası durumunda kısa süre bekleyip tekrar dene
                        if "503" in error_str or "429" in error_str:
                            time.sleep(1.5 * (attempt + 1))
                            continue
                        else:
                            # Farklı bir hata olursa direkt diğer modele geç
                            break

            # Başarılı olursa kelime kelime daktilo efektiyle yazdır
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
                    # Akış sırasında olası kopmalarda bile kullanıcıya çökme göstermeyiz
                    fallback_msg = "Patron atölyede elektrikler anlık gidip geldi ama hallettim! Ne diyorduk?"
                    st.markdown(fallback_msg)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": fallback_msg}
                    )
            else:
                # Tüm yedekler ve denemeler tükense bile uygulama asla hata ekranı vermez, nazikçe bildirir
                safe_msg = "Patron atölye şu an biraz fazla kalabalık (sunucu yoğunluğu). Lütfen 5 saniye sonra tekrar dene, buradayım!"
                st.warning(safe_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": safe_msg}
                )
