import json
import sys
import numpy as np
from sentence_transformers import SentenceTransformer

from semantic_search import EMBEDDING_MODELS, embedding_folder
from text_chunker import chunks_folder


def load_chunks(chunk_size=1200):
    all_chunks = []

    for json_path in sorted(chunks_folder(chunk_size).glob("*.json")):
        print(f"Okunuyor: {json_path.name}")

        with open(json_path, "r", encoding="utf-8") as file:
            all_chunks.extend(json.load(file))

    return all_chunks


def create_embeddings(embedding="MiniLM", chunk_size=1200):
    output_dir = embedding_folder(embedding, chunk_size)
    output_dir.mkdir(parents=True, exist_ok=True)
    chunks = load_chunks(chunk_size)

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
    # python embedding_generator.py                -> MiniLM, 1200 karakterlik parçalar
    # python embedding_generator.py TurkEmbed      -> TurkEmbed (.venv_turkembed ortamında)
    # python embedding_generator.py TurkEmbed 500  -> TurkEmbed, 500 karakterlik parçalar
    embedding = sys.argv[1] if len(sys.argv) > 1 else "MiniLM"
    chunk_size = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
    create_embeddings(embedding, chunk_size)
