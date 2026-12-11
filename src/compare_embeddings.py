from pathlib import Path
import json
import re
import numpy as np
import openpyxl
from sentence_transformers import SentenceTransformer

PROJECT_DIR = Path(__file__).resolve().parent.parent
CHUNKS_FILE = PROJECT_DIR / "Data" / "Embeddings" / "metadata.json"
TEST_FILE = PROJECT_DIR / "gidişat" / "hafta-2" / "Test_V3.xlsx"
OUTPUT_FILE = PROJECT_DIR / "Results" / "Adim5_Embedding_Karsilastirma.xlsx"

MODELS = {
    "MiniLM": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "TurkEmbed": "newmindai/TurkEmbed4Retrieval",
}

TOP_K = 5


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


def find_rank(query_embedding, embeddings, chunks, correct):
    # Doğru sayfadaki ilk parçanın kaçıncı sırada geldiğini bulur
    scores = embeddings @ query_embedding
    order = np.argsort(-scores)

    for rank, index in enumerate(order, start=1):
        chunk = chunks[index]
        if (int(chunk["source"][:2]), chunk["page"]) in correct:
            return rank

    return None


def compare():
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    texts = [chunk["text"] for chunk in chunks]
    questions = load_questions()
    ranks = {}

    for name, model_name in MODELS.items():
        print(f"{name} yükleniyor ve parçalar vektöre çevriliyor...")
        model = SentenceTransformer(model_name, trust_remote_code=True)
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

        ranks[name] = []
        for item in questions:
            query_embedding = model.encode(item["question"], normalize_embeddings=True)
            ranks[name].append(find_rank(query_embedding, embeddings, chunks, item["correct"]))

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Soru bazında"
    sheet.append(["No", "Soru"] + [f"{name} sırası" for name in MODELS])

    for i, item in enumerate(questions):
        sheet.append([item["no"], item["question"]] + [ranks[name][i] for name in MODELS])

    summary = workbook.create_sheet("Özet")
    summary.append(["Model", f"Doğru sayfa ilk {TOP_K}'te (soru)", f"İlk {TOP_K}'te (%)", "İlk sırada (soru)", "Ortalama sıra"])

    print()
    for name in MODELS:
        model_ranks = [rank for rank in ranks[name] if rank is not None]
        in_top_k = sum(1 for rank in model_ranks if rank <= TOP_K)
        first = sum(1 for rank in model_ranks if rank == 1)
        percent = round(100 * in_top_k / len(questions), 1)
        average = round(sum(model_ranks) / len(model_ranks), 1)

        summary.append([name, f"{in_top_k}/{len(questions)}", percent, first, average])
        print(f"{name}: ilk {TOP_K}'te {in_top_k}/{len(questions)} (%{percent}), ilk sırada {first}, ortalama sıra {average}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUTPUT_FILE)
    print(f"\nKaydedildi: {OUTPUT_FILE}")


if __name__ == "__main__":
    compare()
