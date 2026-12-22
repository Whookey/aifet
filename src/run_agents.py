# Adım 6: Ajanlı sistemi 40 test sorusunda çalıştırır.
# Her sorunun bütün adımları (analiz, getirme kontrolü, cevap, cevap kontrolü) ve süreleri kaydedilir.
# Karşılaştırma tablosu bu kayıttan build_tables.py ile çıkarılır.
from pathlib import Path
import openpyxl

from agents import agent_answer
from rag_answer import load_rag
from run_test import OUTPUT_DIR, load_questions, sort_rows

# Taban çizgiyle aynı ayarlar (bkz. README: model ve parça boyu seçimi)
EMBEDDING = "TurkEmbed"
CHUNK_SIZE = 500
TOP_K = 7

OUTPUT_FILE = OUTPUT_DIR / "Adim6_Ajanlar_Kayit.xlsx"

HEADERS = [
    "No", "Soru", "Soru türü", "Olmazsa olmaz bilgiler",
    "Kural: acil mi", "Analiz ajanı", "Analiz süresi (sn)",
    "Getirilen kaynaklar", "Getirme kontrolü: yeterli mi", "Getirme kontrolü süresi (sn)",
    "Cevap", "Cevap süresi (sn)",
    "Cevap kontrolünün bulduğu sorunlar", "Cevap kontrolü süresi (sn)",
    "Yeniden yazılan cevap", "Yeniden yazma süresi (sn)",
]


def run_agents():
    questions = load_questions()
    search_model, embeddings, metadata = load_rag(EMBEDDING, CHUNK_SIZE)

    # Dosya varsa kaldığı yerden devam et
    if Path(OUTPUT_FILE).exists():
        workbook = openpyxl.load_workbook(OUTPUT_FILE)
        sheet = workbook["Kayıt"]
        done = {row[0] for row in sheet.iter_rows(min_row=2, values_only=True)}
    else:
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Kayıt"
        sheet.append(HEADERS)
        done = set()

    print(f"Embedding: {EMBEDDING}, parça boyu: {CHUNK_SIZE}, parça sayısı: {TOP_K}, biten: {len(done)}\n")

    for item in questions:
        if item["no"] in done:
            continue

        print(f"{item['no']}. soru: {item['question']}", flush=True)
        log = agent_answer(item["question"], search_model, embeddings, metadata, TOP_K)
        print(f"   analiz: {log['analysis']}, yeterli: {log['enough']}, sorun: {len(log['problems'])}", flush=True)

        sheet.append([
            item["no"], item["question"], item["type"], item["key_facts"],
            "evet" if log["rule_emergency"] else "hayır", log["analysis"], log["analysis_time"],
            "\n".join(log["sources"]), "evet" if log["enough"] else "hayır", log["check_time"],
            log["answer"], log["answer_time"],
            "\n".join(log["problems"]), log["answer_check_time"],
            log["rewritten"], log["rewrite_time"],
        ])
        workbook.save(OUTPUT_FILE)

    sort_rows(sheet)
    workbook.save(OUTPUT_FILE)
    print(f"\nKaydedildi: {OUTPUT_FILE}")


if __name__ == "__main__":
    # .venv_turkembed ortamında çalıştırılmalı (TurkEmbed için)
    run_agents()
