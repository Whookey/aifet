from pathlib import Path
import json
import re
import sys

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Cleaned"

# Parça boyu (karakter). 1200: ilk sürüm. 500: MiniLM'in okuyabildiği 128 token'a sığan boy
# (Türkçede 1 token ortalama ~4,3 karakter, 128 token ~540 karakter).
CHUNK_SIZE = 1200
MIN_CHUNK_LENGTH = 120


def chunks_folder(chunk_size=CHUNK_SIZE):
    # 1200 karakterlik parçalar eski yerinde (Data/Chunks), diğer boylar kendi klasöründe
    if chunk_size == 1200:
        return PROJECT_DIR / "Data" / "Chunks"
    return PROJECT_DIR / "Data" / f"Chunks_{chunk_size}"


def overlap_sentences(chunk_size):
    # Komşu parçalar arasında tekrar edilen cümle sayısı. Küçük parçada 1 cümle yeterli.
    return 2 if chunk_size >= 1000 else 1


def split_into_sentences(text):
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+|(?=•)", text)

    sentences = []
    for part in parts:
        part = part.strip()
        if part:
            sentences.append(part)

    return sentences


def split_long_sentence(sentence, chunk_size):
    # Parça boyundan uzun bir cümleyi kelime sınırlarından böler
    pieces = []
    current = ""

    for word in sentence.split(" "):
        if current and len(current) + 1 + len(word) > chunk_size:
            pieces.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()

    if current:
        pieces.append(current)

    return pieces


def split_text(text, chunk_size=CHUNK_SIZE):
    sentences = []
    for sentence in split_into_sentences(text):
        sentences += split_long_sentence(sentence, chunk_size)

    overlap = overlap_sentences(chunk_size)
    chunks = []
    current_sentences = []

    for sentence in sentences:
        new_text = " ".join(current_sentences + [sentence])

        if len(new_text) <= chunk_size:
            current_sentences.append(sentence)
            continue

        current_chunk = " ".join(current_sentences)
        if len(current_chunk) >= MIN_CHUNK_LENGTH:
            chunks.append(current_chunk)

        # Önceki parçanın son cümleleri yeni parçanın başına eklenir.
        current_sentences = current_sentences[-overlap:] + [sentence]

        # Küçük parçalarda boy sınırı kesin: tekrar edilen cümle sığmıyorsa atlanır.
        # (1200'lük parçalar önceki sonuçlarla aynı kalsın diye bu kural onlara uygulanmıyor.)
        if chunk_size < 1000 and len(" ".join(current_sentences)) > chunk_size:
            current_sentences = [sentence]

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


def process_text_files(chunk_size=CHUNK_SIZE):
    output_dir = chunks_folder(chunk_size)
    output_dir.mkdir(parents=True, exist_ok=True)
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
                for chunk_text in split_text(page["text"], chunk_size):
                    all_chunks.append({
                        "id": chunk_id,
                        "source": text_path.name,
                        "page": page["page"],
                        "text": chunk_text,
                    })
                    chunk_id += 1

            output_path = output_dir / f"{text_path.stem}.json"

            with open(output_path, "w", encoding="utf-8") as file:
                json.dump(all_chunks, file, ensure_ascii=False, indent=4)

            print(f"Kaydedildi: {output_path.name}")
            print(f"Parça sayısı: {len(all_chunks)}\n")

        except Exception as error:
            print(f"Hata: {text_path.name}")
            print(error)
            print()


if __name__ == "__main__":
    # python text_chunker.py       -> 1200 karakterlik parçalar (Data/Chunks)
    # python text_chunker.py 500   -> 500 karakterlik parçalar (Data/Chunks_500)
    process_text_files(int(sys.argv[1]) if len(sys.argv) > 1 else CHUNK_SIZE)
