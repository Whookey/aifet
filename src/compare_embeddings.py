from pathlib import Path
import re
import numpy as np
import openpyxl
from sentence_transformers import SentenceTransformer

from semantic_search import EMBEDDING_MODELS, load_data, semantic_search

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_DIR / "gidisat" / "hafta-2" / "Test_V3.xlsx"
OUTPUT_FILE = PROJECT_DIR / "Results" / "Adim5_Embedding_Karsilastirma.xlsx"

# Karşılaştırılan model ve parça boyu (karakter) çiftleri
SETUPS = [("MiniLM", 1200), ("MiniLM", 500), ("TurkEmbed", 1200), ("TurkEmbed", 500)]

TOP_K = 5
# LLM'e aynı miktarda metin gitsin: 3 x 1200 karakter ~ 7 x 500 karakter (~3.500 karakter)
SAME_TEXT_K = {1200: 3, 500: 7}


def read_pages(page_text):
    # "26-27" -> [26, 27]   "28, 36" -> [28, 36]
    pages = []
    for part in str(page_text).split(","):
        part = part.strip()
        if "-" in part:
            first, last = part.split("-")
            pages += list(range(int(first), int(last) + 1))
        elif part.isdigit():
            pages.append(int(part))
    return pages


def load_questions():
    sheet = openpyxl.load_workbook(TEST_FILE).active
    questions = []

    for row in sheet.iter_rows(min_row=2, values_only=True):
        number, question, document, page = row[0], row[1], row[3], row[4]

        # Cevabı kaynaklarda olmayan sorular (belge "-") aramayla ölçülemez
        if not isinstance(number, int) or document == "-":
            continue

        # "1 - İlk 72 Saat ve 4 - Yaşamı Sürdürme" + "49 ve 38" -> {(1, 49), (4, 38)}
        document_numbers = re.findall(r"(\d+) -", document)
        page_groups = str(page).split(" ve ")
        correct = set()
        for doc_number, page_group in zip(document_numbers, page_groups):
            for page_number in read_pages(page_group):
                correct.add((int(doc_number), page_number))

        questions.append({"no": number, "question": question, "correct": correct})

    return questions


def is_correct(chunk, correct):
    return (int(chunk["source"][:2]), chunk["page"]) in correct


def semantic_rank(query_embedding, embeddings, metadata, correct):
    # Sadece anlam benzerliğine göre: doğru sayfadaki ilk parçanın sırası
    order = np.argsort(-(embeddings @ query_embedding))
    for rank, index in enumerate(order, start=1):
        if is_correct(metadata[index], correct):
            return rank
    return None


def hybrid_rank(question, model, embeddings, metadata, correct):
    # Sistemin kullandığı arama (%70 anlam + %30 kelime): doğru sayfadaki ilk parçanın sırası
    results = semantic_search(question, model, embeddings, metadata, top_k=len(metadata),
                              min_semantic_score=0, min_score=0)
    for rank, result in enumerate(results, start=1):
        if is_correct(result["chunk"], correct):
            return rank
    return None


def summarize(ranks, k):
    found = [rank for rank in ranks if rank is not None]
    return {
        "top5": sum(1 for rank in found if rank <= TOP_K),
        "same_text": sum(1 for rank in found if rank <= k),
        "first": sum(1 for rank in found if rank == 1),
        "average": round(sum(found) / len(found), 1),
    }


def compare():
    questions = load_questions()
    models = {}
    truncation_rows = []
    rank_columns = {}
    summary_rows = []

    for embedding, chunk_size in SETUPS:
        name = f"{embedding} {chunk_size}"
        print(f"{name} ölçülüyor...")

        if embedding not in models:
            models[embedding] = SentenceTransformer(EMBEDDING_MODELS[embedding], trust_remote_code=True)
        model = models[embedding]
        embeddings, metadata = load_data(embedding, chunk_size)

        # Kesilme: modelin okuyabildiğinden uzun parçalar (fazlası gömmeye girmiyor)
        limit = model.max_seq_length
        tokens = [len(model.tokenizer(chunk["text"])["input_ids"]) for chunk in metadata]
        cut = sum(1 for count in tokens if count > limit)
        truncation_rows.append([name, len(metadata), limit, round(sum(tokens) / len(tokens)), max(tokens),
                                cut, round(100 * cut / len(metadata), 1)])

        semantic_ranks, hybrid_ranks = [], []
        for item in questions:
            query_embedding = model.encode(item["question"], normalize_embeddings=True)
            semantic_ranks.append(semantic_rank(query_embedding, embeddings, metadata, item["correct"]))
            hybrid_ranks.append(hybrid_rank(item["question"], model, embeddings, metadata, item["correct"]))

        rank_columns[name] = hybrid_ranks
        k = SAME_TEXT_K[chunk_size]
        for search, ranks in (("anlamsal", semantic_ranks), ("hibrit", hybrid_ranks)):
            s = summarize(ranks, k)
            summary_rows.append([name, search, f"{s['top5']}/{len(questions)}", f"{s['same_text']}/{len(questions)} (ilk {k})",
                                 s["first"], s["average"]])
            print(f"   {search}: ilk 5'te {s['top5']}, aynı metin miktarında {s['same_text']}, ilk sırada {s['first']}")

    workbook = openpyxl.Workbook()
    summary = workbook.active
    summary.title = "Özet"
    summary.append(["Model ve parça boyu", "Arama", f"Doğru sayfa ilk {TOP_K}'te",
                    "Doğru sayfa LLM'e giden metinde (~3.500 karakter)", "İlk sırada", "Ortalama sıra"])
    for row in summary_rows:
        summary.append(row)

    cut_sheet = workbook.create_sheet("Kesilme")
    cut_sheet.append(["Model ve parça boyu", "Parça sayısı", "Model sınırı (token)", "Ortalama token",
                      "En uzun parça (token)", "Kesilen parça", "Kesilen (%)"])
    for row in truncation_rows:
        cut_sheet.append(row)

    detail = workbook.create_sheet("Soru bazında (hibrit)")
    detail.append(["No", "Soru"] + [f"{name} sırası" for name in rank_columns])
    for i, item in enumerate(questions):
        detail.append([item["no"], item["question"]] + [rank_columns[name][i] for name in rank_columns])

    workbook.save(OUTPUT_FILE)
    print(f"\nKaydedildi: {OUTPUT_FILE}")


if __name__ == "__main__":
    # .venv_turkembed ortamında çalıştırılmalı (TurkEmbed için).
    # Önce 500'lük parçalar ve embeddingleri üretilmeli:
    #   python text_chunker.py 500
    #   python embedding_generator.py MiniLM 500
    #   python embedding_generator.py TurkEmbed 500
    compare()
