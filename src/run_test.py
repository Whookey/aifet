from pathlib import Path
import sys
import time
import openpyxl

from llm_answer import LLM_MODEL, ask_llm
from rag_answer import RAG_TOP_K, load_rag, rag_answer

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_DIR / "gidisat" / "hafta-2" / "Test_V3.xlsx"
OUTPUT_DIR = PROJECT_DIR / "Results"

# Hedef yanıt süresi: bir sorunun tam cevabı en fazla bu kadar saniyede gelmeli.
# Gerekçe Proje Kapsamı_V4'te (literatürde 12-36 sn; bizim sistem ekran kartı olmadan yerel çalışıyor).
TARGET_SECONDS = 30

HEADERS = [
    "No", "Soru", "Soru türü", "Doğru cevap", "Olmazsa olmaz bilgiler", "Beklenen kaynak",
    "RAG'siz LLM cevabı", "RAG'siz süre (sn)",
    "Basit RAG cevabı", "RAG'in getirdiği kaynaklar", "RAG süre (sn)",
    "RAG'siz puan", "RAG puan",
]


def load_questions():
    sheet = openpyxl.load_workbook(TEST_FILE).active
    questions = []

    for row in sheet.iter_rows(min_row=2, values_only=True):
        # Soru satırları sayı ile başlıyor, alttaki özet tablosu atlanıyor
        if not isinstance(row[0], int):
            continue

        questions.append({
            "no": row[0],
            "question": row[1],
            "answer": row[2],
            "source": f"{row[3]} s.{row[4]}",
            "type": row[5],
            "key_facts": row[9],
        })

    return questions


def run_test(output_file, embedding="MiniLM", chunk_size=1200, top_k=RAG_TOP_K, with_llm_only=True):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    questions = load_questions()
    search_model, embeddings, metadata = load_rag(embedding, chunk_size)

    # Dosya varsa kaldığı yerden devam et, biten soruları tekrar sorma
    if Path(output_file).exists():
        workbook = openpyxl.load_workbook(output_file)
        sheet = workbook["Sonuçlar"]
        done = {row[0] for row in sheet.iter_rows(min_row=2, values_only=True)}
    else:
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Sonuçlar"
        sheet.append(HEADERS)
        done = set()

    print(f"Model: {LLM_MODEL}, embedding: {embedding}, parça boyu: {chunk_size}, parça sayısı: {top_k}, "
          f"soru sayısı: {len(questions)}, biten: {len(done)}\n")

    for item in questions:
        if item["no"] in done:
            continue

        print(f"{item['no']}. soru: {item['question']}", flush=True)

        llm_only, llm_time = None, None
        if with_llm_only:
            start = time.time()
            llm_only = ask_llm(item["question"])
            llm_time = round(time.time() - start, 1)

        start = time.time()
        rag, sources = rag_answer(item["question"], search_model, embeddings, metadata, top_k=top_k)
        rag_time = round(time.time() - start, 1)

        print(f"   RAG'siz: {llm_time} sn, RAG: {rag_time} sn", flush=True)

        sheet.append([
            item["no"], item["question"], item["type"], item["answer"], item["key_facts"], item["source"],
            llm_only, llm_time,
            rag, "\n".join(sources), rag_time,
            None, None,
        ])

        # Her sorudan sonra kaydet, yarıda kesilirse sonuçlar kaybolmasın
        workbook.save(output_file)

    sort_rows(sheet)
    workbook.save(output_file)
    print(f"\nKaydedildi: {output_file}")
    print_time_summary(sheet)


def sort_rows(sheet):
    # Satırları soru numarasına göre sıralar (yeniden çalıştırılan sorular sona eklenmiş olabilir)
    rows = sorted(sheet.iter_rows(min_row=2, values_only=True), key=lambda row: row[0])
    sheet.delete_rows(2, sheet.max_row)
    for row in rows:
        sheet.append(row)


def print_time_summary(sheet):
    # Sonuç dosyasındaki süreleri hedefle karşılaştırır
    columns = {"RAG'siz LLM": 7, "Basit RAG": 10}  # süre sütunlarının sırası (0'dan başlayarak)
    print(f"\nHedef yanıt süresi: {TARGET_SECONDS} sn")

    for name, column in columns.items():
        times = [row[column] for row in sheet.iter_rows(min_row=2, values_only=True)
                 if isinstance(row[column], (int, float))]
        if not times:
            continue

        on_target = sum(1 for t in times if t <= TARGET_SECONDS)
        average = sum(times) / len(times)
        print(f"{name}: ortalama {average:.1f} sn, hedefi tutturan {on_target}/{len(times)} soru")


# Deneme türleri: (sonuç dosyası, embedding modeli, parça boyu, parça sayısı, RAG'siz LLM de sorulsun mu)
MODES = {
    "normal": ("Adim5_Test_Sonuclari.xlsx", "MiniLM", 1200, 5, True),
    "turkembed_hiz": ("Adim5_TurkEmbed_3parca.xlsx", "TurkEmbed", 1200, 3, False),
    # Yeni taban çizgi: parça boyu karşılaştırmasında en iyi sonuç (bkz. Adim5_Embedding_Karsilastirma.xlsx)
    "taban": ("Adim6_Taban_Cizgi.xlsx", "TurkEmbed", 500, 7, False),
}

if __name__ == "__main__":
    # python run_test.py                -> RAG'siz LLM + basit RAG (MiniLM, 5 parça)
    # python run_test.py turkembed_hiz  -> basit RAG (TurkEmbed, 1200 karakterlik 3 parça)
    # python run_test.py taban          -> basit RAG (TurkEmbed, 500 karakterlik 7 parça) - yeni taban çizgi
    # TurkEmbed modları .venv_turkembed ortamında çalıştırılmalı
    mode = sys.argv[1] if len(sys.argv) > 1 else "normal"
    file_name, embedding, chunk_size, top_k, with_llm_only = MODES[mode]
    run_test(OUTPUT_DIR / file_name, embedding, chunk_size, top_k, with_llm_only)
