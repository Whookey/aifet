from pathlib import Path
import json
import sys
import numpy as np
from sentence_transformers import SentenceTransformer

from semantic_search import EMBEDDING_MODELS, embedding_folder

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Chunks"


def load_chunks():
    all_chunks = []

    for json_path in sorted(INPUT_DIR.glob("*.json")):
        print(f"Okunuyor: {json_path.name}")

        with open(json_path, "r", encoding="utf-8") as file:
            all_chunks.extend(json.load(file))

    return all_chunks


def create_embeddings(embedding="MiniLM"):
    output_dir = embedding_folder(embedding)
    output_dir.mkdir(parents=True, exist_ok=True)
    chunks = load_chunks()

    if not chunks:
        print("Parça bulunamadı.")
        return

    texts = [chunk["text"] for chunk in chunks]
    print(f"\nToplam parça: {len(texts)}")

    print(f"Model yükleniyor: {EMBEDDING_MODELS[embedding]}")
    # trust_remote_code: TurkEmbed kendi model kodunu Hugging Face'ten indirir
    model = SentenceTransformer(EMBEDDING_MODELS[embedding], trust_remote_code=True)

    print("Embeddingler oluşturuluyor...")
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True)

    embedding_path = output_dir / "embeddings.npy"
    metadata_path = output_dir / "metadata.json"

    np.save(embedding_path, embeddings)

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=4)

    print(f"\nEmbedding sayısı: {len(embeddings)}")
    print(f"Embedding boyutu: {embeddings.shape[1]}")
    print(f"Kaydedildi: {output_dir}")


if __name__ == "__main__":
    # python embedding_generator.py            -> MiniLM
    # python embedding_generator.py TurkEmbed  -> TurkEmbed (.venv_turkembed ortamında)
    create_embeddings(sys.argv[1] if len(sys.argv) > 1 else "MiniLM")
