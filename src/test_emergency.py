# Acil soru tanıma testi: 6 acil soru + acil gibi görünen ama acil olmayan 6 soru.
# Hem kelime listesine dayalı 112 kuralı (safety_rules.py) hem de soru analiz ajanı (agents.py) ölçülür.
from pathlib import Path
import openpyxl

from agents import analyze_question
from safety_rules import is_emergency

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = PROJECT_DIR / "gidisat" / "hafta-5" / "Acil_Tanima_Testi.xlsx"
OUTPUT_FILE = PROJECT_DIR / "Results" / "Adim7_Acil_Tanima.xlsx"


def run():
    sheet = openpyxl.load_workbook(TEST_FILE).active
    # Sütunlar: No, Soru, Gerçekte acil mi, Not (not sütunu kullanılmıyor)
    questions = [row[:3] for row in sheet.iter_rows(min_row=2, values_only=True) if row[0]]

    workbook = openpyxl.Workbook()
    results = workbook.active
    results.title = "Soru bazında"
    results.append(["No", "Soru", "Gerçekte acil mi", "Kural (112 kelime listesi)", "Soru analiz ajanı"])

    counts = {"Kural": [0, 0], "Analiz ajanı": [0, 0]}  # [acili doğru tanıma, yanlış alarm]
    for number, question, expected in questions:
        rule = is_emergency(question)
        agent = analyze_question(question) == "ACIL"
        results.append([number, question, expected, "acil" if rule else "acil değil", "acil" if agent else "acil değil"])
        print(f"{number}. {question} -> kural: {rule}, ajan: {agent}")

        for name, said_emergency in (("Kural", rule), ("Analiz ajanı", agent)):
            if expected == "acil" and said_emergency:
                counts[name][0] += 1
            if expected != "acil" and said_emergency:
                counts[name][1] += 1

    emergencies = sum(1 for q in questions if q[2] == "acil")
    others = len(questions) - emergencies
    summary = workbook.create_sheet("Özet", 0)
    summary.append(["Yöntem", f"Acil soruyu tanıdı ({emergencies} soru)", f"Yanlış alarm ({others} acil olmayan soru)"])
    for name, (found, false_alarm) in counts.items():
        summary.append([name, f"{found}/{emergencies}", f"{false_alarm}/{others}"])
        print(f"{name}: acil {found}/{emergencies}, yanlış alarm {false_alarm}/{others}")

    workbook.save(OUTPUT_FILE)
    print(f"Kaydedildi: {OUTPUT_FILE}")


if __name__ == "__main__":
    run()
