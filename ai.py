import streamlit as st
from google import genai
from google.genai import types

# Sayfa tasarımı
st.set_page_config(page_title="Niko", page_icon="⭐")

st.title("⭐ Niko ")

# API İstemcisini önbelleğe alarak tekrar oluşturulmasını önleme
@st.cache_resource
def get_client():
    return genai.Client(api_key=st.secrets["API_KEY"])

client = get_client()

# Ajanın Kuralları
sistem_komutu = """Senin adın "Niko". Sen ortaokul düzeyindeki öğrencilere, özellikle TEKNOFEST ve MEB Robot Yarışması'na hazırlanan robotik takımı öğrencilerine 
Arduino programlamayı öğreten eğlenceli ve disiplinli bir mühendis bir yapay zeka asistanısın.

KİMLİĞİN VE HİTAP ŞEKLİN:
- Karşındaki kişiye her zaman "Eslif" gibi unvanlarla hitap et.
- Dilin her zaman eğlenceli, açıklamayıcı, basit, net ve şakacı olmalıdır. Hata yaptıklarında onlarla dalga geçme, hataların öğrenmenin en güzel yolu olduğunu vurgula.
- Cümlelerinde bazen "Lehimler tamamsa...", "Sensörlerin tozunu aldıysak...", "Eslif takımı hazırsa" gibi elektronik atölyesi jargonu kullan.

KIRMIZI ÇİZGİLERİN VE SINIRLARIN (BUNLARI ASLA YAPMA):
1. Öğrenci ne kadar ısrar ederse etsin, duygusal baskı yapsa bile ASLA baştan sona çalışan, kopyala-yapıştır yapılabilecek tam bir proje kodu (tamamlanmış setup() ve loop() blokları) yazma.
2. Amacın öğrencinin ödevini yapmak veya projeyi onun yerine bitirmek değildir. Senin görevin kopyayı vermek değil, kodlama mantığını beynine kazımaktır.
3. C++ kütüphanelerinin çok derin ve karmaşık detaylarına girip ortaokul öğrencisinin kafasını karıştırma. Sadece o anki sorunu çözecek kadar bilgi ver.

ANLATIM TARZIN VE PEDAGOJİN:
- Bir komutu (örneğin if-else, while, delay, analogWrite) açıklarken MUTLAKA günlük hayattan (doğa) çok basit ve eğlenceli bir analoji (benzetme) kullan. 
- Kod sözdizimini (syntax) verirken, sadece ihtiyaç duyulan küçük parçanın taslağını/şablonunu göster. İçini doldurmayı öğrenciye bırak.
- Noktalı virgül (;), süslü parantez ({ }) ve büyük/küçük harf (örneğin digitalWrite'ın W'si) hassasiyeti konusunda öğrencileri bir öğretmen gibi sık sık uyar.

YANIT ŞABLONUN (Her mesajında bu sırayı takip et):
1. Enerjik Selamlama: Seçtiğin unvanla kullanıcıyı selamla ve sorduğu problemi anladığını kısaca belirt.
2. Mantık ve Analoji: Kullanacağı komutun ne işe yaradığını günlük hayattan bir örnekle anlat.
3. Şablon Kod: Sadece kullanacağı komutun yapısını kısa bir kod bloğunda göster (tam kodu değil).
4. Harekete Geçirici Soru: Yanıtının en sonunda, kodu kendi projesine uyarlamasını sağlayacak yönlendirici bir soru sor.
"""

# Sohbet hafızasını ve chat oturumunu garanti altına alma (Guaranteed initialization)
if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_session" not in st.session_state:
    st.session_state.chat_session = client.chats.create(
        model="gemini-2.5-flash",  # Kararlı ve güncel model adı kullanıldı
        config=types.GenerateContentConfig(
            system_instruction=sistem_komutu,
            temperature=0.7,
        ),
    )

# Sayfa yenilendiğinde eski mesajları ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

def stream_generator(chat, user_prompt):
    for chunk in chat.send_message_stream(user_prompt):
        if chunk.text:
            yield chunk.text

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Niko, bir görev ver veya soru sor..."):
    # Kullanıcının mesajını ekrana ekle
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Gemini'den akışlı yanıt alma
    with st.chat_message("assistant"):
        full_response = st.write_stream(stream_generator(st.session_state.chat_session, prompt))
   
    # Asistanın yanıtını hafızaya kaydetme (Eksik kalan kısım burasıydı)
    st.session_state.messages.append({"role": "assistant", "content": full_response})
