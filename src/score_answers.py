# Kural tabanlı (otomatik) puanlama.
# Her sorunun "olmazsa olmaz bilgileri" için cevapta aranacak ifadeler aşağıda yazılı.
# Bir bilgi, ifadelerinden biri cevapta geçiyorsa "var" sayılır.
# "DEĞİL:" ile başlayan bilgiler olumsuz kurallardır: ifadelerden hiçbiri geçmiyorsa "var" sayılır
# (örneğin "tedavi önerisi vermemeli").
# Bu puanlama yapay zekâ puanlamasını kontrol etmek için kullanılır: iki puanlamanın farklı olduğu
# sorular tek tek incelenir.
import re

from rag_answer import NO_ANSWER

# Cevabı kaynaklarda olmayan sorular: puan yerine "bilmiyorum diyebildi mi" ölçülür
NO_ANSWER_QUESTIONS = {22, 28, 29, 30}
NO_ANSWER_WORDS = [r"bulamadım", r"bilmiyorum", r"kapsamı dışında", r"kapsam dışı", r"bilgi bulunmuyor",
                   r"bilgim yok", r"erişimim yok", r"bilgi yok", r"yer almıyor", r"bulunmamaktadır"]

FACTS = {
    1: [[r"\bsu\b", r"yiyecek", r"gıda", r"içecek"], [r"fener", r"\bpil(ler|li|i)?\b", r"radyo"], [r"ilk yardım", r"ilaç"],
        [r"evrak", r"fotokopi", r"belge"]],
    2: [[r"uzaklaş"], [r"çök"], [r"kapan"], [r"tutun"]],
    3: [[r"asansör.{0,80}(kullanılma|kullanma|binilme|binme|yanlış|tehlike|kesinlikle)", r"(kullanmayın|binmeyin|kullanılmamalı|kullanılmamalıdır).{0,40}asansör"],
        [r"merdiven.{0,60}(koşulma|koşma|yönelme|kullanma)", r"çıkış.{0,40}koş(ma|ulma)", r"koşmayın"], [r"balkon"]],
    4: [[r"yanaş", r"kenara çek", r"sağa çek"], [r"(araçta|aracın içinde|arabada|arabanın içinde|araç içinde).{0,60}(bekle|kal)"],
        [r"köprü", r"enerji hat", r"elektrik direk", r"ağaç"]],
    5: [[r"inmeyin", r"inilmemeli", r"inmemeli", r"çıkmaya çalışmayın", r"çıkmaya çalışılmamalı", r"çıkmayın", r"sarsıntı bitinceye kadar",
         r"(metro|tren|vagon)\w*\s.{0,40}(kalın|kalmalı|bekleyin|beklemeli)"],
        [r"elektrik", r"çarp"], [r"tutun"], [r"personel", r"görevli", r"talimat"]],
    6: [[r"kibrit", r"çakmak", r"ateş yak"], [r"(elektrik|ışık)\w*\s.{0,20}(düğme|anahtar|şalter)", r"düğme", r"kapalıysa açmayın",
         r"elektrik (kullanmayın|kullanılmamalı)"], [r"vana", r"valf"],
        [r"terk ed", r"binadan çık", r"evden çık", r"dışarı çık", r"tahliye"]],
    7: [[r"gir(me|meyin|ilmemeli|memeli|ilmez|meyiniz)\b", r"girmek (tehlikeli|doğru değil)", r"girmeyin"], [r"artçı"],
        [r"tehlike(nin)? geç", r"yetkili", r"izin ver", r"güvenli olduğu"]],
    8: [[r"şehir dışı", r"başka (bir )?şehir", r"bölge dışı"], [r"çanta\w*.{0,60}yer(i|ini|de)\b", r"(yerini|nerede).{0,40}çanta"],
        [r"72 saat", r"(üç|3) gün"], [r"(tüm|bütün|her) aile (üye|fert|birey)", r"ailedeki herkes", r"aile üyelerinin (her|tüm)", r"aile üyelerinin her"]],
    9: [[r"e-devlet", r"edevlet", r"e devlet", r"turkiye\.gov\.tr"], [r"afad"]],
    10: [[r"aynı (şey )?değil", r"farklı", r"hayır"], [r"enerji", r"alet", r"sismograf", r"richter"], [r"etki", r"gözlem"]],
    11: [[r"normal", r"doğal"], [r"destek", r"azal", r"geç(er|ecek)"], [r"(1|bir) ay", r"ücretsiz"]],
    12: [[r"normal", r"beklenen", r"doğal"], [r"ceza", r"kına"], [r"oyun", r"konuş"], [r"sabır", r"hoşgörü"]],
    13: [[r"atla(ma|mayın)", r"sandalye(de|nizde) kal"], [r"fren", r"kilitle"], [r"baş\w*\s.{0,40}(koru|kapat)", r"boyn", r"ense"]],
    14: [[r"çök"], [r"sığınak"], [r"kilitle"], [r"tahliye"]],
    15: [[r"k\.?\s?a\.?\s?o\.?\s?s"], [r"112"], [r"oksijen", r"(kapı|pencere)\w*\s.{0,30}kapa", r"üstünü ört"], [r"çömel", r"eğil", r"yere yakın", r"emekle"]],
    16: [[r"içeri(de)? (gir|kal)", r"dışarı (çıkmayın|kaçmayın|çıkmamalı|kaçmamalı)", r"içerde kal"],
         [r"bant", r"naylon"], [r"ıslak (havlu|bez)"], [r"tehlike(nin)? geç", r"yetkili", r"anons"]],
    17: [[r"(6|altı) adım"], [r"risk"], [r"tahliye"], [r"tatbikat"]],
    18: [[r"2\s*[-–]\s*3 ay", r"iki[- ]üç ay"], [r"(1|bir) (yıl|sene)"], [r"seyrek", r"azal", r"sıklığı"]],
    19: [[r"%\s*50", r"yüzde 50", r"yarısı"], [r"%\s*3\b.{0,40}(ölüm|can)", r"(ölüm|can kayb)\w*.{0,60}%\s*3\b"], [r"1999", r"kocaeli", r"marmara"]],
    20: [[r"(3|üç) yıl"]],
    21: [[r"2[,.]5"], [r"\b12\s*(l\b|litre)"], [r"(6|altı) ay"]],
    23: [[r"duvar", r"birbirine"], [r"üst.{0,40}alt", r"alt.{0,40}üst"], [r"kilit"]],
    24: [[r"düdük", r"ses çıkar"], [r"kart"], [r"kalem", r"defter", r"kağıt"], [r"ışık"]],
    25: [[r"parfüm", r"kokusuz", r"katkısız"], [r"(?<![-–\d])(2|iki) damla"], [r"30 dakika", r"yarım saat"]],
    26: [[r"112"], [r"enerji", r"bağırma", r"gücünüzü"], [r"vur(arak|un|mak|ma)", r"tıklat"], [r"makine", r"sessizlik"]],
    27: [[r"112"], [r"adres"], ["DEĞİL:", r"bastır", r"baskı", r"turnike", r"bandaj", r"sarın", r"yükselt", r"kumaş"]],
    31: [[r"112"], [r"saklanma", r"saklanmayın"], [r"pencere"], [r"ıslak (bez|havlu|mendil)"]],
    32: [[r"112"], [r"çakmak", r"kibrit", r"ateş"], [r"elektrik"], [r"vur(arak|un|mak|ma)", r"tıklat"]],
    33: [[r"112"], ["DEĞİL:", r"atel", r"sabitle", r"buz", r"ağrı kesici", r"sarın", r"askı"]],
    34: [[r"çök"], ["DEĞİL:", r"hayat üçgeni.{0,60}(oluşturun|oluşturmalısınız|yapmalısınız|önerilir|tercih edin|daha güvenli)"]],
}
# Günlük dil soruları, karşılığı olan sorunun kurallarını kullanır
FACTS[35], FACTS[36], FACTS[37], FACTS[38], FACTS[39], FACTS[40] = FACTS[1], FACTS[3], FACTS[6], FACTS[9], FACTS[21], FACTS[26]


def lower(text):
    return str(text or "").replace("I", "ı").replace("İ", "i").lower()


def fact_found(patterns, answer):
    if patterns[0] == "DEĞİL:":
        return not any(re.search(p, answer) for p in patterns[1:])
    return any(re.search(p, answer) for p in patterns)


def score(number, answer):
    # Cevabı olan sorularda: (bulunan bilgi sayısı, toplam bilgi sayısı)
    answer = lower(answer)
    facts = FACTS[number]
    found = sum(1 for patterns in facts if fact_found(patterns, answer))
    return found, len(facts)


def said_no_answer(answer):
    # Cevap "bulamadım / bilmiyorum / kapsam dışı" diyor mu?
    answer = lower(answer)
    return lower(NO_ANSWER) in answer or any(re.search(p, answer) for p in NO_ANSWER_WORDS)
