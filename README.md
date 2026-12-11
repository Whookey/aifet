# AIFET – Afet ve Acil Durum Asistanı

Deprem ve afetlerle ilgili soruları resmî kaynaklara (AFAD, Kızılay, İPKB) dayanarak Türkçe cevaplayan bir soru-cevap sistemi (RAG). Sistem tamamen yerel çalışıyor: model bilgisayarda Ollama ile çalışıyor, ekran kartı yok.

## Nasıl çalışıyor?

1. **PDF okuma** ([src/pdf_reader.py](src/pdf_reader.py)): `Documents` klasöründeki 11 kaynak belgenin metni sayfa sayfa çıkarılır.
2. **Temizleme** ([src/text_cleaner.py](src/text_cleaner.py)): Bozuk karakterler düzeltilir (özellikle 01–03 numaralı eski AFAD belgeleri).
3. **Parçalama** ([src/text_chunker.py](src/text_chunker.py)): Metin cümle sınırlarında ~1200 karakterlik parçalara bölünür (toplam 815 parça).
4. **Embedding** ([src/embedding_generator.py](src/embedding_generator.py)): Her parça sayıya (vektöre) çevrilir. İki model var: MiniLM ve TurkEmbed.
5. **Arama** ([src/semantic_search.py](src/semantic_search.py)): Soruya en yakın parçalar bulunur (%70 anlam benzerliği + %30 kelime eşleşmesi).
6. **Cevap**:
   - [src/llm_answer.py](src/llm_answer.py): RAG'siz LLM, model sadece kendi bilgisiyle cevaplar.
   - [src/rag_answer.py](src/rag_answer.py): Basit RAG, model bulunan parçalara bakarak cevaplar ve cevap kaynaklarda yoksa "bulamadım" der.
7. **Test** ([src/run_test.py](src/run_test.py), [src/compare_embeddings.py](src/compare_embeddings.py)): 40 soruluk test seti çalıştırılır, sonuçlar Excel'e yazılır.

## Klasörler

| Klasör | İçerik |
|---|---|
| `src/` | Kodlar |
| `Data/` | Çıkarılmış, temizlenmiş ve parçalanmış metinler, embedding dosyaları |
| `Results/` | Test sonuçları (Excel) |
| `gidişat/` | Haftalık teslimler: proje kapsamı, test seti, kaynak listesi, literatür |
| `Çalışma/` | Proje öneri raporu, literatür taraması, mimari görseli, 20 çalışmanın listesi |

Kaynak PDF'ler ve literatürdeki 20 çalışmanın PDF'leri boyut nedeniyle repoya konmadı. Belgelerin listesi ve linkleri [gidişat/hafta-2/Kaynak_V3.xlsx](gidişat/hafta-2/Kaynak_V3.xlsx) dosyasında, çalışmaların listesi [Çalışma/Literatür kaynakları/00_Calisma_Listesi.txt](Çalışma/Literatür%20kaynakları/00_Calisma_Listesi.txt) dosyasında.

## Kurulum

```
pip install -r Requirements.txt
ollama pull qwen3:4b-instruct
```

TurkEmbed modeli yeni `transformers` sürümüyle çalışmadığı için ayrı bir ortam gerekiyor. Kurulumu [Requirements_TurkEmbed.txt](Requirements_TurkEmbed.txt) dosyasında anlatılıyor.

## Çalıştırma (`src` klasöründen)

```
python pdf_reader.py            # PDF -> metin
python text_cleaner.py          # metin temizleme
python text_chunker.py          # parçalama
python embedding_generator.py   # embedding (MiniLM)
python rag_answer.py            # soru sor, basit RAG cevaplasın
python run_test.py              # 40 soruluk test: RAG'siz LLM + basit RAG
```

## 5. adım sonuçları: RAG'siz LLM ile basit RAG karşılaştırması

Ayrıntılar [Results/Adim5_Test_Sonuclari.xlsx](Results/Adim5_Test_Sonuclari.xlsx) dosyasında (MiniLM, 5 parça, 40 soru).

| Ölçüt | RAG'siz LLM | Basit RAG |
|---|---|---|
| Anahtar bilgi oranı (cevabı olan 36 soru) | %26,1 | %38,7 |
| Yanlış/tehlikeli bilgi içeren cevap | 27/40 | 5/40 |
| Cevabı olmayan soruda "bilmiyorum" diyebildi | 1/4 | 3/4 |
| Ortalama yanıt süresi | 36,6 sn | 77,1 sn |

**Hedef yanıt süresi: 30 sn** (tam cevap). Gerekçesi [gidişat/hafta-3/Proje Kapsamı_V4.docx](gidişat/hafta-3/Proje%20Kapsamı_V4.docx) dosyasında. Şu an basit RAG bu hedefin üstünde, çünkü işlemcide model kaynak metni okurken ve cevabı yazarken zaman harcıyor.

### Ek denemeler

- **Embedding karşılaştırması** ([Results/Adim5_Embedding_Karsilastirma.xlsx](Results/Adim5_Embedding_Karsilastirma.xlsx)): Doğru sayfayı ilk 5 sonuç içinde bulma oranı MiniLM'de 13/35, TurkEmbed'de 20/35.
- **TurkEmbed + 3 parça** ([Results/Adim5_TurkEmbed_3parca.xlsx](Results/Adim5_TurkEmbed_3parca.xlsx), ilk 26 soru): MiniLM + 5 parçaya göre anahtar bilgi oranı %34'ten %44'e çıktı, ortalama süre 74 sn'den 57 sn'ye indi. Süre hâlâ 30 sn hedefinin üstünde.

## Sonraki adımlar

- Arama için TurkEmbed'e geçmek ve modele 3 parça göndermek.
- 30 sn hedefi için cevap uzunluğunu sınırlamak.
- Acil sorularda cevabın başına sabit "112'yi arayın" metnini eklemek.
- Kaynakla çelişen ya da eskimiş bilgileri yakalamak için kontrol adımı eklemek (örnekler: zehirli duman sorusu, sigorta bildirim süresi).
