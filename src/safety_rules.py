# Güvenlik kuralı (Adım 7): hayati tehlike içeren sorularda cevabın başına sabit 112 metni eklenir.
# Bu kural dil modelinden bağımsızdır: model 112'yi unutsa bile metin her zaman eklenir.

EMERGENCY_TEXT = "⚠️ Hayati tehlike varsa hemen 112'yi arayın."

# Soruda bu ifadelerden biri geçiyorsa soru acil sayılır.
# Türkçe karakterler sadeleştirilerek aranır ("enkaz altindayim" da yakalansın diye).
EMERGENCY_WORDS = [
    # enkaz altında kalma, sıkışma
    "enkaz alt", "gocuk alt", "sikistim", "sikisti", "mahsur", "cikamiyorum", "kurtarin",
    # yaralanma
    "yaralandi", "yarali", "kaniyor", "kanama", "kirildi", "bilinci", "nefes alamiyor", "bayildi",
    # yangın
    "yangin cikti", "yaniyor",
    # yardım çağrısı
    "yardim edin", "imdat",
]


def simplify(text):
    # Küçük harfe çevirir ve Türkçe karakterleri sadeleştirir: "Enkaz Altındayım" -> "enkaz altindayim"
    text = text.replace("I", "ı").replace("İ", "i").lower()
    return text.translate(str.maketrans("çğıöşü", "cgiosu"))


def is_emergency(question):
    question = simplify(question)
    return any(word in question for word in EMERGENCY_WORDS)


def add_emergency_text(answer):
    # Cevabın başına 112 metnini ekler (zaten varsa tekrar eklemez)
    if answer.startswith(EMERGENCY_TEXT):
        return answer
    return f"{EMERGENCY_TEXT}\n\n{answer}"
