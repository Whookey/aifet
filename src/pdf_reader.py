from pathlib import Path
import fitz

PROJECT_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = PROJECT_DIR / "Documents"
OUTPUT_DIR = PROJECT_DIR / "Data" / "Processed"

PAGES_TO_USE = {
    "05_AFAD_Afet_Turlerine_Gore_Yapisal_Olmayan_Risk_Azaltma.pdf": list(range(87, 109)),
    "11_Kizilay_Guvenli_Yasami_Ogreniyorum_Ogretmen_Kitabi.pdf": list(range(31, 47)) + [101, 102],
}

PAGES_TO_SKIP = {
    "01_AFAD_Ilk72Saat.pdf": list(range(51, 57)),
    "10_IPKB_Engelli_Bireyler_Icin_Afet_ve_Acil_Durum_Planlama_Rehberi.pdf": list(range(30, 36)) + list(range(114, 120)),
}

# Bu belgede sayfalar iki sütunlu. Önce sol sütun, sonra sağ sütun okunur.
TWO_COLUMN_FILES = [
    "10_IPKB_Engelli_Bireyler_Icin_Afet_ve_Acil_Durum_Planlama_Rehberi.pdf",
]


def read_two_columns(page):
    middle = page.rect.width / 2
    blocks = [block for block in page.get_text("blocks") if block[6] == 0]

    # block[0]: bloğun sol kenarı, block[1]: bloğun üst kenarı
    # Önce sol sütundakiler, sonra sağ sütundakiler; her sütunda yukarıdan aşağı
    blocks.sort(key=lambda block: (block[0] > middle, block[1]))

    return "\n".join(block[4] for block in blocks)


def extract_pdf_text(pdf_path):
    text = ""
    document = fitz.open(pdf_path)

    pages_to_use = PAGES_TO_USE.get(pdf_path.name)
    pages_to_skip = PAGES_TO_SKIP.get(pdf_path.name, [])

    for page_number, page in enumerate(document, start=1):
        if pages_to_use is not None and page_number not in pages_to_use:
            continue
        if page_number in pages_to_skip:
            continue

        if pdf_path.name in TWO_COLUMN_FILES:
            page_text = read_two_columns(page)
        else:
            page_text = page.get_text()

        text += f"\n--- PAGE {page_number} ---\n"
        text += page_text

        if len(page_text.strip()) < 20:
            print(f"Uyarı: {page_number}. sayfada metin bulunamadı, sayfa resim olabilir.")

    document.close()
    return text


def process_pdfs():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_files = sorted(PDF_DIR.glob("*.pdf"))

    if not pdf_files:
        print("PDF bulunamadı.")
        return

    print(f"{len(pdf_files)} adet PDF bulundu.\n")

    for pdf_path in pdf_files:
        print(f"Okunuyor: {pdf_path.name}")

        try:
            text = extract_pdf_text(pdf_path)
            output_path = OUTPUT_DIR / f"{pdf_path.stem}.txt"

            with open(output_path, "w", encoding="utf-8") as file:
                file.write(text)

            print(f"Kaydedildi: {output_path.name}")
            print(f"Karakter sayısı: {len(text)}\n")

        except Exception as error:
            print(f"Hata: {pdf_path.name}")
            print(error)
            print()


if __name__ == "__main__":
    process_pdfs()
