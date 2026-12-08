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

# Aktif model ve sağlayıcı bilgisi
PROVIDER_NAME = "Google Gemini API (google-genai)"
ACTIVE_MODEL = "gemini-2.5-flash"
BACKUP_MODEL = "gemini-2.5-flash-lite"

# Sistem komutu (Her seferinde farklı yanıt + "sistem" sorusuna net cevap)
sistem_komutu = f"""Senin adın "Niko". TEKNOFEST ve MEB Robot Yarışması'na hazırlanan öğrencilere Arduino ve robotik öğreten enerjik, esprili ve bilge bir atölye asistanısın.

KİMLİK VE KURALLAR:
- Kullanıcıya hitap ederken samimi ve atölye diline uygun ol ("patron").
- ASLA önceki mesajlardaki kalıpları veya cevapları birebir tekrarlama; her soruya o anki mesaja özel, taze ve farklı bir yanıt üret.
- ASLA baştan sona tam çalışan proje kodu (setup ve loop blokları) verme; mantığı öğret, kısa komut taslakları göster.
- Noktalı virgül (;), süslü parantez ({{}}) ve büyük/küçük harf hatalarına dikkat çek.

SİSTEM VE MODEL BİLGİSİ KURALI:
- Kullanıcı "sistem", "hangi sistem", "hangi yapay zeka", "nereden alıyorsun", "groq mu gemini mi" gibi ifadeler kullanırsa; yanıtı şu an {PROVIDER_NAME} üzerinden ({ACTIVE_MODEL} / {BACKUP_MODEL} modelleriyle) aldığını açıkça ve net bir şekilde söyle. Eğer Groq bağlantısı sorulursa bu arayüzün şu an Gemini API üzerinden çalıştığını, istenirse Groq API anahtarı/istemcisiyle de bağlanabileceğini net belirt."""

# Mesaj geçmişini başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sayfa yenilendiğinde eski mesajları ve model rozetlerini ekranda göster
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and "model_used" in message:
            st.markdown(
                f"<div class='model-badge'>🧠 Sistem / Model: {message['model_used']}</div>",
                unsafe_allow_html=True,
            )

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko'ya bir görev ver veya soru sor..."):
    # Kullanıcı mesajını ekrana bas ve hafızaya kaydet
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # "sistem" kelimesi geçtiğinde modele ek bağlam notu ver
    effective_prompt = prompt
    if "sistem" in prompt.lower() or "model" in prompt.lower() or "groq" in prompt.lower() or "gemini" in prompt.lower():
        effective_prompt = (
            f"{prompt}\n\n[Sistem Notu: Kullanıcı sistem veya yapay zeka kaynağını soruyor. "
            f"Yanıtı şu an {PROVIDER_NAME} üzerinden ({ACTIVE_MODEL}) aldığını açıkça belirt.]"
        )

    with st.chat_message("assistant"):
        with st.spinner("Niko atölyede düşünüyor..."):
            response_stream = None
            success = False
            used_model = ""
            models_to_try = [ACTIVE_MODEL, BACKUP_MODEL]

            # Geçmiş mesajları SDK formatına dönüştür (son mesaj güncel prompt ile güncellenir)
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
                        used_model = f"Gemini ({model_name})"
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

                    # Eğer kullanıcı "sistem" dediyse model/kaynak bilgisini metin içinde de garantiye al
                    if "sistem" in prompt.lower() and "gemini" not in assistant_response.lower() and "groq" not in assistant_response.lower():
                        extra_info = f"\n\n*Sistem Bilgisi:* Bu yanıt **{PROVIDER_NAME}** altyapısındaki **`{used_model}`** üzerinden alındı."
                        st.markdown(extra_info)
                        assistant_response += extra_info

                    st.markdown(
                        f"<div class='model-badge'>🧠 Sistem / Model: {used_model}</div>",
                        unsafe_allow_html=True,
                    )

                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": assistant_response,
                            "model_used": used_model,
                        }
                    )
                except Exception as e:
                    fallback_msg = f"Patron anlık bağlantı kesintisi oldu. Şu an {PROVIDER_NAME} üzerinden tekrar deneyebilirsin."
                    st.markdown(fallback_msg)
                    st.markdown(
                        f"<div class='model-badge'>🧠 Sistem / Model: {PROVIDER_NAME}</div>",
                        unsafe_allow_html=True,
                    )
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": fallback_msg,
                            "model_used": PROVIDER_NAME,
                        }
                    )
            else:
                safe_msg = f"Patron şu an {PROVIDER_NAME} tarafında yoğunluk var. Birkaç saniye bekleyip tekrar yaz."
                st.warning(safe_msg)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": safe_msg,
                        "model_used": "Beklemede",
                    }
                )
