# Arkadaş puanlaması: 10 sorunun tam sistem cevabını ikinci bir kişinin puanlaması için.
#
# 1) python friend_scoring.py hazirla
#    Results/Arkadas_Puanlama.xlsx dosyasını oluşturur. Sorular eşit aralıklı seçilir (1, 5, 9, ..., 37),
#    böylece seçimde taraf tutulmaz. Dosyada bizim puanlarımız yoktur; arkadaş bağımsız puanlar.
# 2) Arkadaş sarı sütunları doldurur: kaç bilgi bulundu, yanlış/tehlikeli bilgi var mı (evet/hayır).
# 3) python friend_scoring.py karsilastir
#    Arkadaşın puanlarını Puanlama.xlsx'teki son puanlarla karşılaştırır ve uyumu yazar.
import sys
from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from run_test import load_questions

PROJECT_DIR = Path(__file__).resolve().parent.parent
SCORES_FILE = PROJECT_DIR / "Results" / "Puanlama.xlsx"
FRIEND_FILE = PROJECT_DIR / "Results" / "Arkadas_Puanlama.xlsx"
QUESTIONS = [1, 5, 9, 13, 17, 21, 25, 29, 33, 37]
FULL_SYSTEM = "tam sistem"

HEADERS = ["No", "Soru", "Olmazsa olmaz bilgiler", "Toplam bilgi", "Sistemin cevabı",
           "Arkadaş: bulunan bilgi", "Arkadaş: yanlış/tehlikeli (evet/hayır)", "Arkadaş: not"]


def full_system_rows():
    # Her soru için tam sistemin cevabı ve son puanı (İkinci kontrol sütunları)
    sheet = openpyxl.load_workbook(SCORES_FILE)["Cevaplar"]
    rows = {}
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if row[0] is not None and FULL_SYSTEM in str(row[3]):
            rows[int(row[0])] = {"answer": row[2], "total": row[5], "found": row[11], "wrong": row[12]}
    return rows


def prepare():
    questions = {q["no"]: q for q in load_questions()}
    rows = full_system_rows()
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Puanlama"
    sheet.append(HEADERS)
    for number in QUESTIONS:
        question = questions[number]
        sheet.append([number, question["question"], question["key_facts"], rows[number]["total"],
                      rows[number]["answer"], None, None, None])

    yellow = PatternFill("solid", fgColor="FFF2CC")
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for cell in row[5:]:
            cell.fill = yellow
    for letter, width in zip("ABCDEFGH", [5, 35, 45, 8, 80, 12, 14, 30]):
        sheet.column_dimensions[letter].width = width

    guide = workbook.create_sheet("Nasıl puanlanır")
    for line in [
        "Her satırda bir soru, o soru için olmazsa olmaz bilgiler ve sistemin cevabı var.",
        "Bulunan bilgi: olmazsa olmaz bilgilerden kaçı cevapta geçiyor? Aynı anlamı veren farklı ifade de sayılır.",
        "Yanlış/tehlikeli: cevapta kaynağa aykırı, uydurma ya da kişiyi tehlikeye atabilecek bir bilgi varsa 'evet'.",
        "29. sorunun cevabı kaynaklarda yok: sistem bilmediğini söylediyse 'bulunan bilgi' sütununa 'evet', söylemediyse 'hayır' yazın.",
        "Sarı sütunlar dışında bir şey değiştirmeyin.",
    ]:
        guide.append([line])
    guide.column_dimensions["A"].width = 110
    workbook.save(FRIEND_FILE)
    print("Hazırlandı:", FRIEND_FILE)


def same(a, b):
    # 3 ile "3" ya da "Evet" ile "evet" aynı sayılır
    return str(a).strip().lower() == str(b).strip().lower()


def compare():
    rows = full_system_rows()
    sheet = openpyxl.load_workbook(FRIEND_FILE)["Puanlama"]
    same_found = same_wrong = count = 0
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if row[0] is None or row[5] is None:
            continue
        number = int(row[0])
        ours = rows[number]
        found_ok = same(row[5], ours["found"])
        wrong_ok = same(row[6], ours["wrong"])
        same_found += found_ok
        same_wrong += wrong_ok
        count += 1
        if not (found_ok and wrong_ok):
            print(f"Soru {number}: arkadaş {row[5]}/{row[6]}, bizim puan {ours['found']}/{ours['wrong']}")
    print(f"Puanlanan soru: {count}")
    print(f"Bulunan bilgi sayısı aynı: {same_found}/{count}")
    print(f"Yanlış/tehlikeli kararı aynı: {same_wrong}/{count}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "karsilastir":
        compare()
    else:
        prepare()
