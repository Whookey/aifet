from pathlib import Path
import json
import re
import numpy as np
from sentence_transformers import SentenceTransformer

PROJECT_DIR = Path(__file__).resolve().parent.parent

# Kullanılabilecek embedding modelleri
# TurkEmbed sadece .venv_turkembed ortamında çalışır (bkz. Requirements_TurkEmbed.txt)
EMBEDDING_MODELS = {
    "MiniLM": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "TurkEmbed": "newmindai/TurkEmbed4Retrieval",
}

MODEL_NAME = EMBEDDING_MODELS["MiniLM"]

SEMANTIC_WEIGHT = 0.70
WORD_WEIGHT = 0.30
MIN_SEMANTIC_SCORE = 0.40
MIN_SCORE = 0.55
TOP_K = 5

STOP_WORDS = {
    "ne", "neler", "nasıl", "neden", "niçin", "hangi", "hangileri",
    "mı", "mi", "mu", "mü", "miyim", "varsa", "nedir",
    "yapılır", "yapılmalı", "yapmalıyım", "kullanılır",
    "çıkılır", "çıkılmalı", "çıkmalı", "olmalı", "olur", "gerekir",
    "etmeli", "etmeliyim", "sırasında", "sonra", "önce",
    "deprem", "afet", "acil", "durum",
}


def embedding_folder(embedding="MiniLM", chunk_size=1200):
    # 1200 karakterlik parçalar: MiniLM eski yerinde (Data/Embeddings), TurkEmbed Data/Embeddings_TurkEmbed
    # Diğer parça boyları: Data/Embeddings_MiniLM_500 gibi
    if chunk_size != 1200:
        return PROJECT_DIR / "Data" / f"Embeddings_{embedding}_{chunk_size}"
    if embedding == "MiniLM":
        return PROJECT_DIR / "Data" / "Embeddings"
    return PROJECT_DIR / "Data" / f"Embeddings_{embedding}"


def load_data(embedding="MiniLM", chunk_size=1200):
    embeddings_file = embedding_folder(embedding, chunk_size) / "embeddings.npy"
    metadata_file = embedding_folder(embedding, chunk_size) / "metadata.json"

    if not embeddings_file.exists() or not metadata_file.exists():
        print("Embedding dosyaları bulunamadı. Önce embedding_generator.py çalıştırılmalı.")
        return None, None

    embeddings = np.load(embeddings_file)

    with open(metadata_file, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if len(embeddings) != len(metadata):
        print("Embedding ve metadata sayıları eşleşmiyor.")
        return None, None

    return embeddings, metadata


def normalize_words(text):
    text = text.replace("I", "ı").replace("İ", "i").lower()
    text = re.sub(r"\W+", " ", text)
    return text.split()


def words_match(query_word, chunk_word):
    if query_word == chunk_word:
        return True

    if len(query_word) < 4 or len(chunk_word) < 4:
        return False

    common_length = 0
    for a, b in zip(query_word, chunk_word):
        if a != b:
            break
        common_length += 1

    if common_length < 4:
        return False

    shorter_length = min(len(query_word), len(chunk_word))
    return common_length / shorter_length >= 0.75


def lexical_score(query, chunk_text):
    query_words = set(word for word in normalize_words(query) if word not in STOP_WORDS)

    if not query_words:
        return 0.0

    chunk_words = normalize_words(chunk_text)
    matched = 0

    for query_word in query_words:
        for chunk_word in chunk_words:
            if words_match(query_word, chunk_word):
                matched += 1
                break

    return matched / len(query_words)


def semantic_search(query, model, embeddings, metadata, top_k=TOP_K,
                    min_semantic_score=MIN_SEMANTIC_SCORE, min_score=MIN_SCORE):
    query_embedding = model.encode(query, normalize_embeddings=True)
    semantic_scores = np.dot(embeddings, query_embedding)

    results = []

    for i, chunk in enumerate(metadata):
        semantic_score = float(semantic_scores[i])

        if semantic_score < min_semantic_score:
            continue

        word_score = lexical_score(query, chunk["text"])
        score = semantic_score * SEMANTIC_WEIGHT + word_score * WORD_WEIGHT

        if score >= min_score:
            results.append({
                "score": score,
                "semantic_score": semantic_score,
                "word_score": word_score,
                "chunk": chunk,
            })

    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:top_k]


def start_search():
    embeddings, metadata = load_data()

    if embeddings is None:
        return

    print("Model yükleniyor...")
    model = SentenceTransformer(MODEL_NAME)

    print("AIFET arama sistemi hazır.")
    print("Çıkmak için 'exit' yazın.\n")

    while True:
        query = input("Sorunuz: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        results = semantic_search(query, model, embeddings, metadata)

        if not results:
            print("\nBu soruya kaynaklarda bir cevap bulamadım. Deprem ve acil durumlarla ilgili sorular sorabilirsiniz.\n")
            continue

        for number, result in enumerate(results, start=1):
            chunk = result["chunk"]
            print(f"\n--- SONUÇ {number} ---")
            print(f"Kaynak: {chunk['source']}, sayfa {chunk['page']}")
            print(f"Puan: {result['score']:.4f} (anlamsal: {result['semantic_score']:.4f}, kelime: {result['word_score']:.4f})")
            print(f"\n{chunk['text']}")

        print()


if __name__ == "__main__":
    start_search()
