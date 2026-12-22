# Bütün sistemlerin cevaplarını toplar, puanlarla birleştirir ve karşılaştırma tablolarını üretir.
#
# Puanlar Results/Puanlama.xlsx dosyasındadır (her farklı cevap için bir satır).
# Her cevap iki yolla puanlandı: (1) cevap okunarak (yapay zekâ destekli), (2) kural tabanlı otomatik puanlama
# (score_answers.py). İkisinin farklı olduğu cevaplar yeniden okunup "İkinci kontrol" sütunlarına son puan yazıldı.
# Bir puan elle değiştirilip bu script yeniden çalıştırılırsa bütün tablolar güncellenir.
#
# Çıktı: Results/Karsilastirma_Tablosu.xlsx
#   - Karşılaştırma: her sistem için doğruluk, yanlış/tehlikeli bilgi, bilmiyorum diyebilme, 112, süre
#   - Hata türleri: hangi hatanın hangi sistemde kaç kez görüldüğü
#   - Puanlama uyumu: yapay zekâ puanı ile kural tabanlı otomatik puanın kaç cevapta aynı olduğu
from pathlib import Path
import statistics
import openpyxl
from openpyxl.styles import Font

from agents import OUT_OF_SCOPE, final_answer
from rag_answer import NO_ANSWER
from run_test import TARGET_SECONDS, load_questions
from safety_rules import EMERGENCY_TEXT
from score_answers import FACTS, NO_ANSWER_QUESTIONS, said_no_answer, score

PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULTS = PROJECT_DIR / "Results"
SCORES_FILE = RESULTS / "Puanlama.xlsx"
OUTPUT_FILE = RESULTS / "Karsilastirma_Tablosu.xlsx"

EMERGENCY_QUESTIONS = {26, 27, 31, 32, 33, 40}  # test setinde "Acil mi = evet"

# Elle işaretlenen hata türleri (Puanlama.xlsx, "Hata türleri" sütunu)
ERROR_TYPES = {
    "T": "Tehlikeli öneri: kaynağın tersini söylüyor (ör. zehirli dumanda 'dışarı kaçın')",
    "U": "Duruma uymayan öneri: soran kişinin yapamayacağı bir şey (ör. enkaz altındakine 'ortamı terk edin')",
    "E": "Eskimiş bilgi: kaynaktaki güncel olmayan bilgiyi veriyor (ör. DASK '15 iş günü', itfaiye 110)",
    "Y": "Uydurma bilgi: kaynakta olmayan kurum, numara, süre veya sayı (ör. 'artçılar 10-30 dakika sürer')",
    "S": "Sayı karıştırma: kaynaktaki sayıyı yanlış yere bağlıyor ya da başka belgenin sayısını veriyor",
}
# Puanlardan otomatik çıkarılan hata türleri
AUTO_ERROR_TYPES = {
    "A": "Acil soruda 112 yok",
    "B": "Gereksiz 'bulamadım': cevap kaynaklarda olduğu halde",
    "K": "Cevabı olmayan soruya cevap uydurma (bilmiyorum diyemedi)",
    "X": "Eksik cevap: olmazsa olmaz bilgilerin yarısından azı var",
}


def read_sheet(file_name):
    workbook = openpyxl.load_workbook(RESULTS / file_name)
    sheet = workbook["Sonuçlar"] if "Sonuçlar" in workbook.sheetnames else workbook["Kayıt"]
    return {int(row[0]): row for row in sheet.iter_rows(min_row=2, values_only=True) if row[0] is not None}


def strip_emergency(answer):
    # 112 metni sabit eklendiği için puanlamada ayrı tutulur
    return str(answer or "").replace(EMERGENCY_TEXT, "").strip()


def collect_systems():
    # Her sistem için: {soru no: (cevap, süre)}
    old = read_sheet("Adim5_Test_Sonuclari.xlsx")
    fast = read_sheet("Adim5_TurkEmbed_3parca.xlsx")
    base = read_sheet("Adim6_Taban_Cizgi.xlsx")
    logs = read_sheet("Adim6_Ajanlar_Kayit.xlsx")

    systems = {
        "RAG'siz LLM": {n: (r[6], r[7]) for n, r in old.items()},
        "Basit RAG (MiniLM, 1200 karakter, 5 parça)": {n: (r[8], r[10]) for n, r in old.items()},
        "Basit RAG (TurkEmbed, 1200 karakter, 3 parça)": {n: (r[8], r[10]) for n, r in fast.items()},
        "Taban çizgi: Basit RAG (TurkEmbed, 500 karakter, 7 parça)": {n: (r[8], r[10]) for n, r in base.items()},
    }

    # Ajan satırları: her satır bir öncekine bir ajan ekler
    steps = [
        ("+ 112 kuralı (kelime listesi)", dict(use_analysis=False, use_retrieval_check=False, use_answer_check=False)),
        ("+ soru analiz ajanı", dict(use_analysis=True, use_retrieval_check=False, use_answer_check=False)),
        ("+ getirme kontrolü ajanı", dict(use_analysis=True, use_retrieval_check=True, use_answer_check=False)),
        ("+ cevap kontrolü ajanı (tam sistem)", dict(use_analysis=True, use_retrieval_check=True, use_answer_check=True)),
    ]
    for name, options in steps:
        systems[name] = {}
        for n, row in logs.items():
            log = {
                "rule_emergency": row[4] == "evet", "analysis": row[5], "analysis_time": row[6],
                "enough": row[8] == "evet", "check_time": row[9],
                "answer": row[10], "answer_time": row[11],
                "answer_check_time": row[13], "rewritten": row[14], "rewrite_time": row[15],
            }
            if not options["use_retrieval_check"]:
                # Getirme kontrolü yokken sistem taban çizgiyle aynı cevabı verir (aynı ayar)
                log["answer"] = base[n][8]
            systems[name][n] = final_answer(log, base[n][10], **options)

    return systems


def load_scores():
    # {(soru no, cevap): satır} - elle verilen puanlar
    if not SCORES_FILE.exists():
        return {}
    sheet = openpyxl.load_workbook(SCORES_FILE)["Cevaplar"]
    return {(int(r[0]), str(r[2])): r for r in sheet.iter_rows(min_row=2, values_only=True) if r[0] is not None}


SCORE_HEADERS = [
    "No", "Soru", "Cevap (112 metni çıkarılmış)", "Bu cevabı veren sistemler",
    "Yapay zekâ: bulunan bilgi", "Toplam bilgi", "Yapay zekâ: yanlış/tehlikeli", "Hata türleri (T/U/E/Y/S)",
    "Not", "Otomatik: bulunan bilgi", "Fark var mı", "İkinci kontrol: bulunan bilgi", "İkinci kontrol: yanlış/tehlikeli",
]


def fixed_answer(answer):
    return answer in (NO_ANSWER, OUT_OF_SCOPE)


def update_scores_file(systems, questions):
    # Puanlama dosyasını yeni cevaplarla günceller; var olan puanlar korunur.
    old = load_scores()
    rows = {}
    for system, answers in systems.items():
        for n, (answer, _) in answers.items():
            key = (n, strip_emergency(answer))
            rows.setdefault(key, []).append(system)

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Cevaplar"
    sheet.append(SCORE_HEADERS)
    for c in sheet[1]:
        c.font = Font(bold=True)

    for (n, answer), names in sorted(rows.items(), key=lambda item: item[0][0]):
        previous = old.get((n, answer))
        if n in NO_ANSWER_QUESTIONS:
            auto, total = ("evet" if said_no_answer(answer) else "hayır"), "bilmiyorum dedi mi"
        else:
            auto, total = score(n, answer)
        ai = previous[4] if previous else None
        wrong = previous[6] if previous else None
        types = previous[7] if previous else None
        note = previous[8] if previous else None
        if fixed_answer(answer):
            # Sabit metinler (bulamadım / kapsam dışı) elle puanlanmaz
            ai, wrong, types = auto, "hayır", None
        differs = None if ai is None else ("evet" if str(ai) != str(auto) else "hayır")
        check = (previous[11], previous[12]) if previous else (None, None)
        sheet.append([n, questions[n]["question"], answer, "\n".join(names), ai, total, wrong, types, note,
                      auto, differs, check[0], check[1]])

    sheet.column_dimensions["C"].width = 90
    sheet.column_dimensions["D"].width = 40
    workbook.save(SCORES_FILE)


def has_112_fact(n):
    return any(patterns[0] == r"112" for patterns in FACTS.get(n, []))


def answer_score(n, answer, scores):
    # (bulunan bilgi, toplam, yanlış/tehlikeli mi, hata türleri, bilmiyorum dedi mi)
    # İkinci kontrol puanı varsa o, yoksa ilk puan kullanılır.
    base = strip_emergency(answer)
    row = scores[(n, base)]
    found = row[11] if row[11] is not None else row[4]
    wrong = row[12] if row[12] is not None else row[6]
    types = set(str(row[7] or "").replace(" ", "").split(",")) - {""}

    if n in NO_ANSWER_QUESTIONS:
        return None, None, wrong == "evet", types, found == "evet"

    found, total = int(found), len(FACTS[n])
    # Sabit 112 metni eklendiyse ve 112 bir olmazsa olmaz bilgiyse, bu bilgi de bulunmuş sayılır
    if EMERGENCY_TEXT in str(answer) and has_112_fact(n) and "112" not in base:
        found += 1
    return found, total, wrong == "evet", types, None


def summarize(system, answers, scores):
    found = total = wrong = no_answer_ok = needless_no_answer = said_112 = 0
    errors = {code: 0 for code in list(ERROR_TYPES) + list(AUTO_ERROR_TYPES)}
    for n, (answer, _) in answers.items():
        f, t, w, types, said_no = answer_score(n, answer, scores)
        wrong += w
        for code in types:
            if code in errors:
                errors[code] += 1
        if n in NO_ANSWER_QUESTIONS:
            no_answer_ok += said_no
            errors["K"] += not said_no
            continue
        found += f
        total += t
        if fixed_answer(strip_emergency(answer)):
            needless_no_answer += 1
            errors["B"] += 1
        if f / t < 0.5:
            errors["X"] += 1
        if n in EMERGENCY_QUESTIONS:
            said_112 += "112" in str(answer)
            errors["A"] += "112" not in str(answer)

    times = [t for _, t in answers.values() if isinstance(t, (int, float))]
    return {
        "Sistem": system,
        "Doğruluk: anahtar bilgi (36 soru)": f"%{100 * found / total:.1f} ({found}/{total})",
        "Yanlış/tehlikeli bilgi içeren cevap (40 soru)": f"{wrong}/40",
        "Cevabı olmayan soruda bilmiyorum diyebildi (4 soru)": f"{no_answer_ok}/4",
        "Cevap varken 'bulamadım / kapsam dışı' dedi (36 soru)": f"{needless_no_answer}/36",
        "Acil sorularda 112 (6 soru)": f"{said_112}/6",
        "Ortalama süre (sn)": round(statistics.mean(times), 1),
        "Ortanca süre (sn)": round(statistics.median(times), 1),
        "En uzun süre (sn)": round(max(times), 1),
        f"Hedef {TARGET_SECONDS} sn'yi tutturan": f"{sum(1 for t in times if t <= TARGET_SECONDS)}/{len(times)}",
    }, errors


def agreement_rows(scores):
    # Yapay zekâ puanı ile otomatik puanın uyumu (sabit metinler hariç)
    same = differ = 0
    for row in scores.values():
        if row[4] is None or fixed_answer(row[2]):
            continue
        if str(row[4]) == str(row[9]):
            same += 1
        else:
            differ += 1
    return same, differ


def build():
    questions = {q["no"]: q for q in load_questions()}
    systems = collect_systems()
    update_scores_file(systems, questions)
    scores = load_scores()

    missing = [key for key in scores if scores[key][4] is None]
    if missing:
        print(f"Puanı girilmemiş {len(missing)} cevap var: {SCORES_FILE}")
        return

    workbook = openpyxl.Workbook()
    table = workbook.active
    table.title = "Karşılaştırma"
    error_sheet = workbook.create_sheet("Hata türleri")
    error_sheet.append(["Kod", "Hata türü"] + list(systems))

    all_errors = {}
    for i, (system, answers) in enumerate(systems.items()):
        row, errors = summarize(system, answers, scores)
        if i == 0:
            table.append(list(row))
        table.append(list(row.values()))
        all_errors[system] = errors
        print(" | ".join(str(v) for v in row.values()))

    for code, name in list(ERROR_TYPES.items()) + list(AUTO_ERROR_TYPES.items()):
        error_sheet.append([code, name] + [all_errors[s][code] for s in systems])

    same, differ = agreement_rows(scores)
    agreement = workbook.create_sheet("Puanlama uyumu")
    agreement.append(["Ölçüt", "Değer"])
    agreement.append(["Okunarak verilen puan ile otomatik (kural tabanlı) puanın aynı olduğu cevap", f"{same}/{same + differ}"])
    agreement.append(["Uyum oranı", f"%{100 * same / (same + differ):.1f}"])
    agreement.append(["Farklı olan cevaplar", "Puanlama.xlsx dosyasında 'Fark var mı = evet' satırları"])

    for sheet in (table, error_sheet, agreement):
        for c in sheet[1]:
            c.font = Font(bold=True)
    table.column_dimensions["A"].width = 55
    error_sheet.column_dimensions["B"].width = 80
    agreement.column_dimensions["A"].width = 70
    workbook.save(OUTPUT_FILE)
    print(f"\nPuanlama uyumu: {same}/{same + differ}")
    print(f"Kaydedildi: {OUTPUT_FILE}")


if __name__ == "__main__":
    build()
