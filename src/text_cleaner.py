from pathlib import Path
import re

PROJECT_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_DIR / "Data" / "Processed"
OUTPUT_DIR = PROJECT_DIR / "Data" / "Cleaned"

CHARACTER_REPLACEMENTS = {
    "›": "ı",
    "ﬂ": "ş",
    "¤": "ğ",
    "‹": "İ",
    "ﬁ": "Ş",
    "⁄": "Ğ",
}

OLD_AFAD_FILES = ("01_", "02_", "03_")

OLD_AFAD_REPLACEMENTS = {
    "È": "ı",
    "ë": "ş",
    "è": "ğ",
    "é": "İ",
    "ê": "Ş",
    "×": "ı",
    "ù": "ğ",
    "ú": "İ",
    "À": "fi",
}

SMALL_FONT_WORDS = {
    "oluütur": "oluştur",
    "Beü ": "Beş ",
    "kuüa": "kuşa",
    "eüya": "eşya",
    "üematik": "şematik",
    "düüme": "düşme",
    "davranıüı": "davranışı",
    "Bütünleüik": "Bütünleşik",
}

# 2. belgenin 21. sayfası farklı şekilde bozuk (ör. "Kişi" yerine "Ki\x0bi").
# Eşlemeyi bu sayfanın çıkan metnine bakarak buldum.
PAGE_21_REPLACEMENTS = {
    "\x08": "ğ",
    "\x03": "ğ",
    "\x0b": "ş",
    "\x18": "ı",
    "\t": "İ",
    "ehir içi": "Şehir içi",  # "Ş" harfi PDF'ten hiç çıkmıyor
}


def clean_page_21(text):
    start = text.find("--- PAGE 21 ---")
    end = text.find("--- PAGE 22 ---")
    page_text = text[start:end]

    for wrong_character, correct_character in PAGE_21_REPLACEMENTS.items():
        page_text = page_text.replace(wrong_character, correct_character)

    # Bu sayfada "ı" harfi "2" olarak çıkıyor ("hazırlık" -> "haz2rl2k").
    # Sadece harfin yanındaki 2'ler değişir, "112" gibi sayılar bozulmaz.
    page_text = re.sub(r"(?<=[a-zA-ZçğıöşüÇĞİÖŞÜ])2|2(?=[a-zçğıöşü])", "ı", page_text)

    return text[:start] + page_text + text[end:]


def clean_text(text, file_name):
    if file_name.startswith("02_"):
        text = clean_page_21(text)

    if file_name.startswith(OLD_AFAD_FILES):
        for wrong_character, correct_character in OLD_AFAD_REPLACEMENTS.items():
            text = text.replace(wrong_character, correct_character)
        for wrong_word, correct_word in SMALL_FONT_WORDS.items():
            text = text.replace(wrong_word, correct_word)

    for wrong_character, correct_character in CHARACTER_REPLACEMENTS.items():
        text = text.replace(wrong_character, correct_character)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")
    text = text.replace("\t", " ")
    text = re.sub(r"[\x03\x05\x06\x07]", "-", text)
    text = re.sub(r"(\w)- *\n\s*([a-zçğıöşü])", r"\1\2", text)
    return text.strip()


def process_text_files():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    text_files = sorted(INPUT_DIR.glob("*.txt"))

    if not text_files:
        print("Metin dosyası bulunamadı.")
        return

    print(f"{len(text_files)} adet metin dosyası bulundu.\n")

    for text_path in text_files:
        print(f"Temizleniyor: {text_path.name}")

        try:
            with open(text_path, "r", encoding="utf-8") as file:
                original_text = file.read()

            cleaned_text = clean_text(original_text, text_path.name)
            output_path = OUTPUT_DIR / text_path.name

            with open(output_path, "w", encoding="utf-8") as file:
                file.write(cleaned_text)

            print(f"Kaydedildi: {output_path.name}")
            print(f"Önce: {len(original_text)} karakter, sonra: {len(cleaned_text)} karakter\n")

        except Exception as error:
            print(f"Hata: {text_path.name}")
            print(error)
            print()


if __name__ == "__main__":
    process_text_files()
