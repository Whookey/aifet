# Hafta-5 geri bildirimine yanıtlar

Bu belgede hafta-5 geri bildirimindeki ([hafta-5-geri-bildirim.docx](hafta-5-geri-bildirim.docx)) her maddede ne yaptığımı ve sonucun hangi dosyada olduğunu yazdım. Bütün sonuç tabloları [README](../../README.md) dosyasının "Sonuçlar" bölümünde.

## Kalan konu 1: Puanlama ve aynı koşullar

| İstenen | Yapılan | Dosya |
|---|---|---|
| 40 sorunun puanlarının kontrolü, farkın raporlanması | Her cevap iki ayrı yolla puanlandı: (1) cevap okunarak, yapay zekâ desteğiyle; (2) kural tabanlı otomatik puanlama ([src/score_answers.py](../../src/score_answers.py)). Puanlanan 174 farklı cevabın 152'sinde iki puan aynı (%87,4). Kurallar dondurulduktan sonra puanlanan 104 yeni cevapta uyum %85,6. Farklı olan 22 cevap yeniden okundu ve son puan "İkinci kontrol" sütunlarına yazıldı. Bunların 3'ünde otomatik puan haklı bulundu. | [Results/Puanlama.xlsx](../../Results/Puanlama.xlsx), [Results/Karsilastirma_Tablosu.xlsx](../../Results/Karsilastirma_Tablosu.xlsx) ("Puanlama uyumu" sayfası) |
| 10 soruyu bir arkadaşa puanlatma | Eşit aralıklı seçilen 10 soru (1, 5, 9, ..., 37) için tam sistemin cevapları, bizim puanlarımız gösterilmeden bir arkadaşa puanlatıldı. Bulunan bilgi sayısı 10/10 soruda, yanlış/tehlikeli kararı 8/10 soruda aynı çıktı. Farklı iki soru: 13'te arkadaş "tekerleklerinizi kilitleyin (kilidini açın)" ifadesini çelişkili bulup yanlış/tehlikeli saydı; bu itiraz haklı, ama tablolardaki puan değiştirilmedi. 33'te arkadaş "112 önerilmiyor" dedi; puanlama dosyasında sabit eklenen 112 metni cevaptan çıkarılmış olduğu için arkadaş onu görmedi, tam sistemde bu soruda 112 metni var. | [Results/Arkadas_Puanlama.xlsx](../../Results/Arkadas_Puanlama.xlsx), [src/friend_scoring.py](../../src/friend_scoring.py) |
| Bütün soruların aynı ayarla çalıştırılması | RAG'siz LLM ve MiniLM RAG'in 1-16. soruları 17-40. sorularla aynı 1024 token sınırıyla yeniden çalıştırıldı. Bütün sistemler aynı ayarla ölçüldü (temperature 0, 1024 token). | [Results/Adim5_Test_Sonuclari.xlsx](../../Results/Adim5_Test_Sonuclari.xlsx) |
| TurkEmbed + 3 parçanın 40 soruda tamamlanması | Kalan 14 soru (27-40) aynı ayarla çalıştırıldı. | [Results/Adim5_TurkEmbed_3parca.xlsx](../../Results/Adim5_TurkEmbed_3parca.xlsx) |

Ölçüm sırasında bir sorun fark ettim: Ollama aynı başlangıca sahip komutları önbellekte tutuyor. Yarıda kesilen bir denemeden sonra bazı sürelerin gerçekte olduğundan kısa ölçüldüğünü gördüm. Önbellek temizlenip bu sorular yeniden çalıştırıldı (taban çizgide 16 ve 22. sorular, ajanlarda 1-13. sorular).

## Kalan konu 2: Acil sorularda 112

| İstenen | Yapılan | Dosya |
|---|---|---|
| README tablosuna "Acil sorularda 112" satırı | Eklendi: RAG'siz 4/6, MiniLM RAG 1/6. Tablodaki bütün sistemler için ayrı ayrı var. | [README](../../README.md) |
| Kural ile sabit 112 metni, 6 acil soruda ölçüm | [src/safety_rules.py](../../src/safety_rules.py): kelime listesiyle acil soru tanınıyor ve cevabın başına modelden bağımsız olarak "⚠️ Hayati tehlike varsa hemen 112'yi arayın." ekleniyor. 6 acil sorunun 6'sında 112 var (önce 1/6). | [Results/Karsilastirma_Tablosu.xlsx](../../Results/Karsilastirma_Tablosu.xlsx) |
| 6 acil gibi görünen acil olmayan soruyla yanlış alarm ölçümü | 6 soru yazıldı. Kural: acil 6/6, yanlış alarm 3/6. Soru analiz ajanı: acil 6/6, yanlış alarm 0/6. Tam sistemde ikisi birlikte kullanılıyor (biri acil derse 112 eklenir), çünkü gereksiz bir 112 satırı kaçırılan bir acil durumdan daha az zararlı. | [Acil_Tanima_Testi.xlsx](Acil_Tanima_Testi.xlsx), [Results/Adim7_Acil_Tanima.xlsx](../../Results/Adim7_Acil_Tanima.xlsx), [src/test_emergency.py](../../src/test_emergency.py) |
| Hata türleri tablosu (32. soru gibi duruma uymayan öneriler tehlikeli sayılarak) | Tablo hazırlandı. Türler: T (kaynağın tersi), U (duruma uymayan öneri), E (eskimiş bilgi), Y (uydurma), S (sayı karıştırma). Puanlardan otomatik çıkarılan türler: A (acil soruda 112 yok), B (gereksiz "bulamadım"), K (cevabı olmayan soruya cevap uydurma), X (eksik cevap). 32. soru gibi öneriler U olarak tehlikeli sayıldı. | [Results/Karsilastirma_Tablosu.xlsx](../../Results/Karsilastirma_Tablosu.xlsx) ("Hata türleri" sayfası) |

## Kalan konu 3: Parça boyu

| İstenen | Yapılan | Dosya |
|---|---|---|
| Token sayıları ve kesilen parçalar | 1200 karakter: ortalama 231, en uzun 417 token. MiniLM'de (sınır 128) 815 parçanın 736'sı (%90,3) kesiliyor, TurkEmbed'de (sınır 512) hiçbiri kesilmiyor. | [Results/Adim5_Embedding_Karsilastirma.xlsx](../../Results/Adim5_Embedding_Karsilastirma.xlsx) ("Kesilme" sayfası) |
| Parça boyunun ayarlanması ve karşılaştırmanın tekrarı | 500 karakterlik parçalar oluşturuldu (2.102 parça, en uzun 219 token; MiniLM'de %5,6 kesiliyor, TurkEmbed'de hiç kesilmiyor). Doğru sayfanın modele giden metinde olduğu soru sayısı: MiniLM 10/35 → 23/35, TurkEmbed 21/35 → 27/35. | Aynı dosya, "Özet" sayfası; [src/text_chunker.py](../../src/text_chunker.py), [src/compare_embeddings.py](../../src/compare_embeddings.py) |
| Seçilen model ve parça boyu, gerekçesiyle | TurkEmbed4Retrieval + 500 karakter + 7 parça (modele giden metin yine ~3.500 karakter). Gerekçeler README'de. | [README](../../README.md) |

**Taban çizgi hakkında not:** Geri bildirimde taban çizgi olarak TurkEmbed + 3 parça önerilmişti. Parça boyu karşılaştırmasında 500 karakterlik parçalar daha iyi sonuç verdiği için taban çizgiyi TurkEmbed + 500 karakter + 7 parça olarak aldım. TurkEmbed + 3 parça da 40 soruda tamamlandı ve karşılaştırma tablosunda ayrı bir satır olarak duruyor. Doğrulukları aynı (%46,2), ama yeni taban çizgide yanlış/tehlikeli cevap 10'dan 6'ya, gereksiz "bulamadım" 4'ten 2'ye, ortalama süre 52,3 sn'den 43,2 sn'ye düştü.

## Konu 4: Ajanlar (6. adım)

| İstenen | Yapılan |
|---|---|
| Taban çizgi, aynı ayarlarla 40 soru | [Results/Adim6_Taban_Cizgi.xlsx](../../Results/Adim6_Taban_Cizgi.xlsx) |
| Soru analiz ajanı (acil / kapsam dışı / bilgi, acilde 112) | [src/agents.py](../../src/agents.py), `analyze_question`. Test setinde acil 6/6. Cevabı olmayan 28, 29 ve 30. soruları doğru olarak kapsam dışı saydı, 22. soruyu kaçırdı. Cevabı olan 3 ve 25. soruları yanlışlıkla kapsam dışı saydı. |
| Getirme yeterliliği kontrolü; cevabı olmayan 4 soru ve "bulamadım" denen 5 soruda ölçüm | `check_retrieval`. Cevabı olmayan 4 sorunun 2'sini (28, 29) yakaladı. MiniLM RAG'in "bulamadım" dediği 5 sorunun 2'sinde (7, 20) doğru sayfa gerçekten gelmemişti ve kontrol bunları yetersiz buldu. Diğer 3'ü (4, 11, 12) yeni taban çizgide zaten doğru getiriliyor ve kontrol bunları geçirdi. Cevabı olan 4 soruda gereksiz "yetersiz" dedi. |
| Cevap tutarlılığı kontrolü (sayılar ve kritik ifadeler: 21/39 su, 34 hayat üçgeni) | `check_answer`: sayı kuralı (cevaptaki sayılar kaynakta geçiyor mu) ve modelle çelişki kontrolü. Sorun varsa cevap bir kez yeniden yazılıyor. 16. sorudaki "dışarı kaçın" cevabını yakaladı. 34. soruda cevap "hayat üçgeni yerine Çök-Kapan-Tutun" oldu. 39. soruda su miktarı "2,5-3 L" diye düzeltildi ama 12 L bilgisi düştü. |
| Her ajan için tabloya bir satır: doğruluk, yanlış/tehlikeli, bilmiyorum, 112, süre | README'deki karşılaştırma tablosu. Ortanca ve en uzun süre de eklendi. Her ajanın her sorudaki girdisi, çıktısı ve süresi: [Results/Adim6_Ajanlar_Kayit.xlsx](../../Results/Adim6_Ajanlar_Kayit.xlsx). |
| Ajan çatısı kararı | Düz Python fonksiyonları. Gerekçe README'de: akış sabit ve doğrusal, LangGraph bir şey katmadan bağımlılık ve öğrenme yükü getirirdi. Her ajan bir parametreyle açılıp kapatılabildiği için tablo satırları tek bir çalıştırmadan üretildi. |

Ajanların ilk denemesindeki komutlar hatalıydı (analiz ajanı bilgi sorularını "kapsam dışı" sayıyordu, getirme kontrolü çok katıydı, sayı kontrolü madde numaralarını sayı sanıyordu). Komutları test sorularına benzemeyen örneklerle yeniden yazıp denemeyi baştan yaptım. İlk deneme [Results/Adim6_Ajanlar_Kayit_ilk_deneme.xlsx](../../Results/Adim6_Ajanlar_Kayit_ilk_deneme.xlsx) dosyasında saklandı.

**Özet bulgu:** Ajanlar yanlış/tehlikeli cevapları 6'dan 4'e, 112 eksikliğini 5'ten 0'a indirdi. Ama getirme ve cevap kontrolü bazı doğru cevapları da "bulamadım"a çevirdi (gereksiz "bulamadım" 2'den 8'e). Doğruluk %51,3'ten (yalnızca 112 kuralıyla) %41,2'ye düştü ve ortalama süre 52,2 sn'ye çıktı. Kalan 4 hata, modelin kendi kendine kontrol edemediği türden: kaynaktaki eskimiş bilgi (22. soru) ve enkaz altındaki kişiye kurtarıcılar için yazılmış öneriler (26, 32, 40. sorular).

## Küçük notlar

| Not | Yapılan |
|---|---|
| Türkçe karaktersiz dosya adları | `gidişat` → `gidisat`, `Çalışma` → `calisma`; içlerindeki dosyalar da Türkçe karaktersiz ve boşluksuz adlandırıldı. |
| Öğrenci numarası geçen dosyalar | Depodan kaldırıldı ve `.gitignore`'a eklendi. |
| PDF'siz çalışma | README'ye eklendi: çıkarılmış metinler, parçalar ve embedding dosyaları `Data/` klasöründe hazır. |
| hafta-3 literatür notu | Depodan çıkarıldı. Değişiklik (Özek yerine Toraman vd., 2023) literatür taramasının yeni sürümüne işlendi: [Literatur_Taramasi_V4.docx](Literatur_Taramasi_V4.docx). |
| Ortanca ve en uzun süre | Bütün tablolarda ortalama, ortanca ve en uzun süre birlikte veriliyor. |

## Kontrol listesi

- [x] Bütün puanlar kontrol edildi; farklar raporlandı (iki ayrı puanlama ve farkların yeniden okunması).
- [x] 40 soru aynı ayarlarla (token sınırı, parça sayısı) çalıştırıldı.
- [x] TurkEmbed + 3 parça 40 sorunun tamamında ölçüldü.
- [x] Parça boyu gömme modelinin sınırına uygun; kesilme raporu var.
- [x] README'deki tabloda "acil sorularda 112" satırı var.
- [x] Acil sorularda 112 metni modelden bağımsız olarak veriliyor ve ölçüldü.
- [x] Her ajan tek tek eklenip aynı tabloyla ölçüldü.
- [x] Hata türleri tablosu hazırlandı.

Not: Bu çalışmada kodlama, puanlama ve yazım aşamalarında yapay zekâ desteği aldım.
