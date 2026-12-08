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

# Yeni Google GenAI SDK İstemcisi
client = genai.Client(api_key=st.secrets["API_KEY"])

# Net Flash-Lite model tanımları
PROVIDER_NAME = "Google Gemini API"
PRIMARY_FLASH_LITE = "gemini-3.5-flash-lite"
FALLBACK_FLASH_LITE = "gemini-2.5-flash-lite"

# Sistem komutu
sistem_komutu = f"""Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino ve robotik öğreten enerjik, esprili ve bilge bir atölye asistanısın.

KİMLİK VE KURALLAR:
- Kullanıcıya hitap ederken "patron" de.
- ASLA önceki cevapları tekrarlama; her soruya o anki mesaja özel, farklı ve akıcı bir yanıt üret.
- ASLA baştan sona tam çalışan proje kodu (setup ve loop blokları) verme; mantığı öğret, kısa komut taslakları göster.
- Noktalı virgül (;), süslü parantez ({{}}) ve büyük/küçük harf hatalarına dikkat çek.

SİSTEM VE FLASH-LITE SÜRÜM KURALI:
- Kullanıcı "sistem", "hangi sistem", "hangi model", "kaç flash lite" veya "nereden alıyorsun" diye sorarsa; yanıtı {PROVIDER_NAME} üzerinden hangi Flash-Lite sürümünü (örneğin {PRIMARY_FLASH_LITE} veya yedek olarak {FALLBACK_FLASH_LITE}) kullandığını açıkça ve net bir şekilde söyle."""

# Mesaj geçmişini başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sayfa yenilendiğinde eski mesajları ve model rozetlerini ekranda göster
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "model_used" in message:
            st.markdown(
                f"<div class='model-badge'>⚡ Flash-Lite Sürümü: {message['model_used']}</div>",
                unsafe_allow_html=True,
            )

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    # Kullanıcı mesajını ekrana bas ve hafızaya kaydet
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Sistem veya Flash-Lite sürümü sorulursa ek bağlam notu ekle
    effective_prompt = prompt
    lower_prompt = prompt.lower()
    if any(k in lower_prompt for k in ["sistem", "model", "flash", "gemini", "groq", "nereden"]):
        effective_prompt = (
            f"{prompt}\n\n[Sistem Notu: Yanıtın {PROVIDER_NAME} üzerinden Flash-Lite modeliyle "
            f"({PRIMARY_FLASH_LITE} / {FALLBACK_FLASH_LITE}) üretildiğini açıkça belirt.]"
        )

    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            response_stream = None
            success = False
            used_model = ""
            models_to_try = [PRIMARY_FLASH_LITE, FALLBACK_FLASH_LITE]

            # Geçmiş mesajları SDK formatına dönüştür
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

            # Flash-Lite modellerini sırayla dene
            for model_name in models_to_try:
                if success:
                    break
                for attempt in range(2):
                    try:
                        response_stream = client.models.generate_content_stream(
                            model=model_name,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                system_instruction=sistem_komutu,
                                temperature=0.85,
                            ),
                        )
                        success = True
                        used_model = model_name
                        break
                    except Exception as e:
                        error_str = str(e)
                        if "503" in error_str or "429" in error_str:
                            time.sleep(1.5)
                            continue
                        else:
                            break

            if success and response_stream:
                try:
                    def stream_data():
                        for chunk in response_stream:
                            if chunk.text:
                                yield chunk.text

                    assistant_response = st.write_stream(stream_data())

                    # "sistem" dendiğinde Flash-Lite sürümünü metinde de net ver
                    if "sistem" in lower_prompt and used_model.lower() not in assistant_response.lower():
                        sistem_notu = f"\n\n*Sistem Bilgisi:* Bu yanıt **{PROVIDER_NAME}** üzerinden **`{used_model}`** modeli ile alındı."
                        st.markdown(sistem_notu)
                        assistant_response += sistem_notu

                    st.markdown(
                        f"<div class='model-badge'>⚡ Flash-Lite Sürümü: {used_model}</div>",
                        unsafe_allow_html=True,
                    )

                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": assistant_response,
                            "model_used": used_model,
                        }
                    )
                except Exception:
                    fallback_msg = f"Patron anlık sinyal kesintisi oldu. Şu an {PROVIDER_NAME} ({PRIMARY_FLASH_LITE}) ile tekrar deneyebilirsin."
                    st.markdown(fallback_msg)
                    st.markdown(
                        f"<div class='model-badge'>⚡ Flash-Lite Sürümü: {PRIMARY_FLASH_LITE}</div>",
                        unsafe_allow_html=True,
                    )
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": fallback_msg,
                            "model_used": PRIMARY_FLASH_LITE,
                        }
                    )
            else:
                safe_msg = f"Patron şu an {PROVIDER_NAME} ({PRIMARY_FLASH_LITE}) tarafında yoğunluk var. Birkaç saniye bekleyip tekrar yaz."
                st.warning(safe_msg)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": safe_msg,
                        "model_used": "Beklemede",
                    }
                )
