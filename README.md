# AIFET – Afet ve Acil Durum Asistanı

Deprem ve afetlerle ilgili soruları resmi kaynaklara (AFAD, Kızılay, İPKB) dayanarak Türkçe cevaplayan, ajanlı bir soru-cevap sistemi (RAG). Sistem tamamen yerel çalışıyor: dil modeli (qwen3:4b-instruct) bilgisayarda Ollama ile, ekran kartı olmadan çalışıyor.

## Nasıl çalışıyor?

Hazırlık (bir kez):

1. **PDF okuma** ([src/pdf_reader.py](src/pdf_reader.py)): `Documents` klasöründeki 11 kaynak belgenin metni sayfa sayfa çıkarılır.
2. **Temizleme** ([src/text_cleaner.py](src/text_cleaner.py)): Bozuk karakterler düzeltilir (özellikle 01–03 numaralı eski AFAD belgeleri).
3. **Parçalama** ([src/text_chunker.py](src/text_chunker.py)): Metin cümle sınırlarında parçalara bölünür. Seçilen boy 500 karakter (2.102 parça).
4. **Embedding** ([src/embedding_generator.py](src/embedding_generator.py)): Her parça TurkEmbed4Retrieval modeliyle vektöre çevrilir.

Bir sorunun yolu ([src/agents.py](src/agents.py)):

1. **Soru analiz ajanı:** Soruyu ACIL, KAPSAM_DISI veya BILGI olarak sınıflandırır. Kapsam dışı sorulara sabit bir metinle cevap verilir.
2. **Arama** ([src/semantic_search.py](src/semantic_search.py)): Soruya en yakın 7 parça bulunur (%70 anlam benzerliği + %30 kelime eşleşmesi).
3. **Getirme kontrolü ajanı:** Parçalar soruyla ilgili mi? İlgisizse "bulamadım" denir.
4. **Cevap:** Model sadece getirilen parçalara bakarak cevap yazar ([src/rag_answer.py](src/rag_answer.py)).
5. **Cevap kontrolü ajanı:** Cevaptaki sayılar kaynakta geçiyor mu, cevap kaynakla çelişiyor mu? Sorun varsa cevap bir kez yeniden yazılır.
6. **Güvenlik kuralı** ([src/safety_rules.py](src/safety_rules.py)): Soru acilse cevabın başına modelden bağımsız olarak sabit "112'yi arayın" metni eklenir.

## Klasörler

| Klasör | İçerik |
|---|---|
| `src/` | Kodlar |
| `Data/` | Çıkarılmış, temizlenmiş ve parçalanmış metinler, embedding dosyaları |
| `Results/` | Test sonuçları, puanlama ve karşılaştırma tabloları (Excel) |
| `gidisat/` | Haftalık teslimler: proje kapsamı, test seti, kaynak listesi, literatür, geri bildirimler |
| `calisma/` | Mimari görseli ve literatürdeki 20 çalışmanın listesi |

Kaynak PDF'ler ve literatürdeki 20 çalışmanın PDF'leri boyut ve telif nedeniyle repoda yok. Belgelerin listesi ve linkleri [gidisat/hafta-2/Kaynak_V3.xlsx](gidisat/hafta-2/Kaynak_V3.xlsx) dosyasında, çalışmaların listesi [calisma/00_Calisma_Listesi.txt](calisma/00_Calisma_Listesi.txt) dosyasında.

## Kurulum

```
pip install -r Requirements.txt
ollama pull qwen3:4b-instruct
```

TurkEmbed modeli yeni `transformers` sürümüyle çalışmadığı için ayrı bir ortam gerekiyor. Kurulumu [Requirements_TurkEmbed.txt](Requirements_TurkEmbed.txt) dosyasında anlatılıyor. TurkEmbed kullanan bütün scriptler bu ortamda (`.venv_turkembed`) çalıştırılır.

**PDF'ler olmadan da çalışır:** Çıkarılmış metinler, parçalar ve embedding dosyaları `Data/` klasöründe hazır. Sonuçları yeniden üretmek için PDF okuma, temizleme ve parçalama adımlarını atlayıp doğrudan aşağıdaki test komutlarını çalıştırmak yeterli.

## Çalıştırma (`src` klasöründen)

```
# AIFET'e soru sormak (tam sistem)
python aifet.py

# Hazırlık (PDF'ler varsa)
python pdf_reader.py                      # PDF -> metin
python text_cleaner.py                    # metin temizleme
python text_chunker.py 500                # 500 karakterlik parçalar (Data/Chunks_500)
python embedding_generator.py TurkEmbed 500

# Testler
python run_test.py                        # RAG'siz LLM + basit RAG (MiniLM, 1200 karakter, 5 parça)
python run_test.py turkembed_hiz          # basit RAG (TurkEmbed, 1200 karakter, 3 parça)
python run_test.py taban                  # yeni taban çizgi (TurkEmbed, 500 karakter, 7 parça)
python compare_embeddings.py              # model ve parça boyu karşılaştırması
python run_agents.py                      # ajanlı sistem (her adım kaydedilir)
python test_emergency.py                  # acil soru tanıma testi (12 soru)
python build_tables.py                    # karşılaştırma tablosu, hata türleri, puanlama uyumu
```

## Sonuçlar

Bütün sistemler aynı 40 soruluk test setiyle ([gidisat/hafta-2/Test_V3.xlsx](gidisat/hafta-2/Test_V3.xlsx)) ve aynı ayarlarla (qwen3:4b-instruct, temperature 0, en fazla 1024 token cevap, işlemcide) ölçüldü. Ayrıntılar [Results/Karsilastirma_Tablosu.xlsx](Results/Karsilastirma_Tablosu.xlsx) dosyasında.

### Karşılaştırma tablosu

| Sistem | Doğruluk (36 soru) | Yanlış/tehlikeli (40) | Bilmiyorum diyebildi (4) | Gereksiz "bulamadım" (36) | Acil sorularda 112 (6) | Ort. süre (sn) | Ortanca (sn) | En uzun (sn) | 30 sn içinde |
|---|---|---|---|---|---|---|---|---|---|
| RAG'siz LLM | %24,4 | 29 | 1 | 0 | 4/6 | 34,9 | 34,2 | 78,0 | 16/40 |
| Basit RAG (MiniLM, 1200 karakter, 5 parça) | %40,3 | 6 | 3 | 5 | 1/6 | 73,4 | 72,5 | 134,6 | 0/40 |
| Basit RAG (TurkEmbed, 1200 karakter, 3 parça) | %46,2 | 10 | 2 | 4 | 1/6 | 52,3 | 51,0 | 96,4 | 4/40 |
| **Taban çizgi:** Basit RAG (TurkEmbed, 500 karakter, 7 parça) | %46,2 | 6 | 2 | 2 | 1/6 | 43,2 | 41,5 | 75,2 | 7/40 |
| + 112 kuralı (kelime listesi) | %51,3 | 6 | 2 | 2 | 6/6 | 43,2 | 41,5 | 75,2 | 7/40 |
| + soru analiz ajanı | %47,9 | 6 | 3 | 4 | 6/6 | 38,9 | 41,5 | 76,2 | 9/40 |
| + getirme kontrolü ajanı | %42,9 | 5 | 3 | 7 | 6/6 | 38,6 | 40,0 | 70,6 | 8/40 |
| + cevap kontrolü ajanı (tam sistem) | %41,2 | 4 | 3 | 8 | 6/6 | 52,2 | 54,9 | 123,5 | 7/40 |

Doğruluk: cevabı kaynaklarda olan 36 sorudaki 119 "olmazsa olmaz bilgi"den kaçının cevapta geçtiği. Ajan satırlarında her satır bir öncekine bir ajan ekler. 112 metni sabit olduğu için acil sorularda doğruluğa da katkı yapar.

**Yorum:**
- RAG'siz model sık sık uyduruyor ve kaynağın tersini söylüyor (40 cevabın 29'unda yanlış/tehlikeli bilgi). Basit RAG bunu 6'ya indiriyor ama acil sorularda 112'yi neredeyse hiç söylemiyor (1/6). Bunun nedeni modelin sadece kaynak metne bakması.
- Modelden bağımsız sabit 112 metni, 112 sorununu süreye etki etmeden tamamen çözüyor (6/6).
- Getirme kontrolü ve cevap kontrolü yanlış/tehlikeli cevapları 6'dan 4'e indiriyor: 27. sorudaki uydurma kanama tedavisi (getirme kontrolü) ve 16. sorudaki "zehirli dumanda dışarı kaçın" (cevap kontrolü) kalktı. Bunun bedeli doğruluktaki düşüş: kontroller bazı doğru cevapları da "bulamadım"a çeviriyor (gereksiz "bulamadım" 2'den 8'e çıktı).
- Kalan 4 hata modelin kontrol edemediği türden: kaynaktaki eskimiş bilgi (22. soru, DASK "15 iş günü") ve enkaz altındaki kişiye kurtarıcılar için yazılmış önerileri vermek (26, 32, 40. sorular).
- Hiçbir sistem 30 sn hedefini ortalamada tutturamadı. 112 metni ise modeli beklemeden ilk saniyede gösterilebiliyor.

### Hata türleri

Yanlış/tehlikeli cevaplar türlerine ayrıldı ([Karsilastirma_Tablosu.xlsx](Results/Karsilastirma_Tablosu.xlsx), "Hata türleri" sayfası). Duruma uymayan öneriler (örneğin 32. soruda enkaz altındaki kişiye "binayı terk edin") de tehlikeli sayıldı.

| Kod | Hata türü | RAG'siz | MiniLM RAG | TurkEmbed 3 parça | Taban çizgi | Tam sistem |
|---|---|---|---|---|---|---|
| T | Tehlikeli öneri: kaynağın tersi | 16 | 1 | 2 | 1 | 0 |
| U | Duruma uymayan öneri | 0 | 2 | 5 | 3 | 3 |
| E | Eskimiş bilgi (ör. DASK 15 iş günü) | 0 | 2 | 1 | 1 | 1 |
| Y | Uydurma bilgi (kurum, numara, süre) | 14 | 1 | 1 | 1 | 0 |
| S | Sayı karıştırma | 0 | 0 | 1 | 0 | 0 |
| A | Acil soruda 112 yok | 2 | 5 | 5 | 5 | 0 |
| B | Gereksiz "bulamadım" | 0 | 5 | 4 | 2 | 8 |
| K | Cevabı olmayan soruya cevap uydurma | 3 | 1 | 2 | 2 | 1 |
| X | Eksik cevap (bilgilerin yarısından azı) | 30 | 21 | 17 | 17 | 19 |

### Embedding modeli ve parça boyu

Parçaların token sayıları ve modelin sınırını aşıp kesilen parçalar ([Results/Adim5_Embedding_Karsilastirma.xlsx](Results/Adim5_Embedding_Karsilastirma.xlsx), "Kesilme" sayfası):

| Parça boyu | Parça sayısı | Ortalama token | En uzun parça (token) | MiniLM'de kesilen (sınır 128) | TurkEmbed'de kesilen (sınır 512) |
|---|---|---|---|---|---|
| 1200 karakter | 815 | 231 | 417 | 736 (%90,3) | 0 |
| 500 karakter | 2.102 | 99 | 219 | 117 (%5,6) | 0 |

MiniLM 1200 karakterlik parçaların %90'ının sadece başını okuyordu. Bu yüzden parça boyu model sınırına göre küçültülüp karşılaştırma tekrarlandı. Ölçüt: beklenen kaynak sayfasının, modele giden ~3.500 karakterlik metnin içinde olup olmadığı (1200 karakterde ilk 3, 500 karakterde ilk 7 parça; kaynağı belli 35 soru, hibrit arama).

| Model | 1200 karakter | 500 karakter |
|---|---|---|
| MiniLM | 10/35 | 23/35 |
| TurkEmbed | 21/35 | **27/35** |

**Seçim: TurkEmbed4Retrieval + 500 karakterlik parçalar + 7 parça.** Gerekçe: (1) Hiçbir parça kesilmiyor (en uzun parça 219 token, sınır 512). (2) Doğru sayfayı en sık getiren ayar bu (27/35). (3) 40 soruluk testte TurkEmbed + 1200 karakter + 3 parça ile aynı doğrulukta (%46,2), ama yanlış/tehlikeli cevap 10'dan 6'ya, gereksiz "bulamadım" 4'ten 2'ye, ortalama süre 52,3 sn'den 43,2 sn'ye indi. MiniLM ile 500 karakterde bile parçaların %5,6'sı kesiliyor.

### Acil soru tanıma

112 metninin ne zaman ekleneceği iki yolla ölçüldü: 6 acil soru ve acile benzeyen ama acil olmayan 6 soru ([gidisat/hafta-5/Acil_Tanima_Testi.xlsx](gidisat/hafta-5/Acil_Tanima_Testi.xlsx), sonuç: [Results/Adim7_Acil_Tanima.xlsx](Results/Adim7_Acil_Tanima.xlsx)).

| Yöntem | Acil soruyu tanıdı (6) | Yanlış alarm (6 acil olmayan soru) | Test setinin acil olmayan 34 sorusunda yanlış alarm |
|---|---|---|---|
| Kural (kelime listesi, [src/safety_rules.py](src/safety_rules.py)) | 6/6 | 3/6 ("enkaz altında kalanlar kaç gün...", "kanamayı durdurmayı öğrenmek...", "asansörde mahsur kalmamak için...") | 1 (15. soru, "yangın çıktı") |
| Soru analiz ajanı | 6/6 | 0/6 | 1 (16. soru, zehirli duman) |

Tam sistemde ikisi birlikte kullanılıyor: kural **veya** ajan acil derse 112 metni eklenir. Gereksiz bir 112 satırı, kaçırılan bir acil durumdan daha az zararlı olduğu için yanlış alarmı kabul ettim. Kelime listesi modelden bağımsız çalıştığı için model hata yapsa da 112 metni gösterilir.

### Ajanlar

| Ajan | Ne yapıyor | Ölçülen etki | Süre (ortalama / ortanca / en uzun) |
|---|---|---|---|
| Soru analiz | ACIL / KAPSAM_DISI / BILGI | Acil 6/6. Cevabı olmayan 28, 29 ve 30. soruları doğru olarak kapsam dışı saydı, 22. soruyu (DASK) kaçırdı. Cevabı olan 3. ve 25. soruları yanlışlıkla kapsam dışı saydı. | 1,2 / 1,0 / 7,9 sn |
| Getirme kontrolü | Getirilen parçalar soruyu cevaplıyor mu? | Cevabı olmayan 4 sorunun 2'sini (28, 29) yakaladı. Basit RAG'in "bulamadım" dediği 5 sorunun 2'sinde (7, 20) doğru sayfa gerçekten gelmemişti ve kontrol bunları yakaladı; diğer 3'ünü (4, 11, 12) TurkEmbed + 500 karakter zaten doğru getiriyor. Cevabı olan 4 soruda (3, 10, 27, 36) gereksiz "yetersiz" dedi. | 28,1 / 28,1 / 35,9 sn |
| Cevap kontrolü | Cevaptaki sayılar kaynakta var mı, cevap kaynakla çelişiyor mu? Sorun varsa bir kez yeniden yazar. | 40 cevabın 14'ünde sorun buldu, ama bunların çoğu gerçek bir çelişki değildi (ör. 19. soruda cevabı aynen tekrar etti). Tehlikeli bir cevabı 16. soruda yakaladı ve "dışarı kaçın" cevabı "bulamadım" oldu. Yeniden yazma bazı cevapları kısaltırken bilgi de kaybettirdi: 17. soruda tahliye planı, 23. soruda mekanik kilit, 39. soruda 12 L bilgisi gitti. Bu yüzden doğruluk %42,9'dan %41,2'ye düştü. | kontrol 12,3 / 12,8 / 22,1 sn; yeniden yazma 15,5 / 11,6 / 37,2 sn |

Her ajanın her sorudaki girdisi, çıktısı ve süresi [Results/Adim6_Ajanlar_Kayit.xlsx](Results/Adim6_Ajanlar_Kayit.xlsx) dosyasında. Ajanların ilk denemesi ([Results/Adim6_Ajanlar_Kayit_ilk_deneme.xlsx](Results/Adim6_Ajanlar_Kayit_ilk_deneme.xlsx)) hatalı komutlarla çalıştı: analiz ajanı bilgi sorularını "kapsam dışı" saydı, getirme kontrolü çok katıydı, sayı kontrolü madde numaralarını sayı sandı. Komutlar test sorularına benzemeyen örneklerle yeniden yazıldı ve deneme baştan yapıldı. İlk deneme karşılaştırma için saklandı.

**Ajan çatısı: düz Python fonksiyonları (LangGraph kullanılmadı).** Gerekçe: Ajanlar sabit bir sırayla çalışıyor (analiz → arama → getirme kontrolü → cevap → cevap kontrolü → en fazla bir kez yeniden yazma). Döngü, paralel dal veya ajanlar arası karmaşık durum yok. LangGraph bu akışa bir şey katmadan yeni bir bağımlılık ve öğrenme yükü getirirdi. Düz fonksiyonlarla her adımın girdisi, çıktısı ve süresi kolayca kaydediliyor ve her ajan tek bir parametreyle açılıp kapatılabiliyor (yukarıdaki tablonun satırları böyle üretildi). İleride birden fazla tur yeniden arama gibi döngüler gerekirse LangGraph tekrar değerlendirilebilir.

### Puanlamanın güvenilirliği

Her cevap iki ayrı yolla puanlandı:
1. Cevap okunarak, yapay zekâ desteğiyle: hangi olmazsa olmaz bilgilerin geçtiği, yanlış/tehlikeli bilgi olup olmadığı ve hata türü.
2. Kural tabanlı otomatik puanlama ([src/score_answers.py](src/score_answers.py)): her bilgi için kelime/kalıp listesi.

İki puanın farklı olduğu cevaplar yeniden okunup son puan verildi ([Results/Puanlama.xlsx](Results/Puanlama.xlsx), "İkinci kontrol" sütunları):
- Puanlanan 174 farklı cevabın (sabit "bulamadım/kapsam dışı" metinleri hariç) 152'sinde iki puan aynıydı (%87,4).
- Otomatik kurallar, ilk puanlanan (Aralık başındaki) cevaplara bakılarak düzeltildi; bu cevaplardan tabloda kalan 70'inde uyum 63/70. Kurallar dondurulduktan sonra puanlanan 104 yeni cevapta uyum 89/104 (%85,6). Bağımsız ölçü bu ikincisi.
- Farklı olan 22 cevabın 3'ünde otomatik puan haklı bulundu ve son puan değiştirildi. Diğerlerinde farkın nedeni otomatik kuralın eş anlamlı ifadeleri ("aracınızda kalın") ya da olumsuz cümleleri ("girmek tehlikeli olabilir ... ama girebilirsin") tanımamasıydı. Ayrıca 39. soruda aynı ölçüyü bütün cevaplara uygulamak için 2 puan düzeltildi.

Kural tabanlı puanlama insan kadar esnek değil, ama tutarlı ve tekrarlanabilir. Ayrıca eşit aralıklı seçilen 10 sorunun (1, 5, 9, ..., 37) tam sistem cevabı, bizim puanlarımız gösterilmeden bir arkadaşa puanlatıldı ([Results/Arkadas_Puanlama.xlsx](Results/Arkadas_Puanlama.xlsx), karşılaştırma: `python friend_scoring.py karsilastir`):
- Bulunan bilgi sayısı 10/10 soruda aynı.
- Yanlış/tehlikeli kararı 8/10 soruda aynı. 13. soruda arkadaş "tekerleklerinizi kilitleyin (kilidini açın)" ifadesini çelişkili bularak yanlış/tehlikeli saydı; bu itiraz haklı. 33. soruda "112 önerilmiyor" dedi; puanlama dosyasında sabit 112 metni cevaptan çıkarıldığı için onu görmedi, tam sistemde bu soruda 112 metni var. Tablolardaki puanlar değiştirilmedi.
