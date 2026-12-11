from pathlib import Path
import json
import re

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Cleaned"
OUTPUT_DIR = PROJECT_DIR / "Data" / "Chunks"

CHUNK_SIZE = 1200
OVERLAP_SENTENCES = 2
MIN_CHUNK_LENGTH = 120


def split_into_sentences(text):
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+|(?=•)", text)

    sentences = []
    for part in parts:
        part = part.strip()
        if part:
            sentences.append(part)

    return sentences


def split_text(text):
    sentences = split_into_sentences(text)
    chunks = []
    current_sentences = []

    for sentence in sentences:
        new_text = " ".join(current_sentences + [sentence])

        if len(new_text) <= CHUNK_SIZE:
            current_sentences.append(sentence)
            continue

        current_chunk = " ".join(current_sentences)
        if len(current_chunk) >= MIN_CHUNK_LENGTH:
            chunks.append(current_chunk)

        current_sentences = current_sentences[-OVERLAP_SENTENCES:] + [sentence]

    last_chunk = " ".join(current_sentences)
    if len(last_chunk) >= MIN_CHUNK_LENGTH:
        chunks.append(last_chunk)

    return chunks


def extract_pages(text):
    parts = re.split(r"--- PAGE (\d+) ---", text)
    pages = []

    for i in range(1, len(parts), 2):
        page_number = int(parts[i])
        page_text = parts[i + 1].strip()

        if page_text:
            pages.append({"page": page_number, "text": page_text})

    return pages


def process_text_files():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    text_files = sorted(INPUT_DIR.glob("*.txt"))

    if not text_files:
        print("Metin dosyası bulunamadı.")
        return

    print(f"{len(text_files)} adet metin dosyası bulundu.\n")

    for text_path in text_files:
        print(f"Parçalara ayrılıyor: {text_path.name}")

        try:
            with open(text_path, "r", encoding="utf-8") as file:
                text = file.read()

            all_chunks = []
            chunk_id = 1

            for page in extract_pages(text):
                for chunk_text in split_text(page["text"]):
                    all_chunks.append({
                        "id": chunk_id,
                        "source": text_path.name,
                        "page": page["page"],
                        "text": chunk_text,
                    })
                    chunk_id += 1

            output_path = OUTPUT_DIR / f"{text_path.stem}.json"

            with open(output_path, "w", encoding="utf-8") as file:
                json.dump(all_chunks, file, ensure_ascii=False, indent=4)

            print(f"Kaydedildi: {output_path.name}")
            print(f"Parça sayısı: {len(all_chunks)}\n")

        except Exception as error:
            print(f"Hata: {text_path.name}")
            print(error)
            print()


if __name__ == "__main__":
    process_text_files()
