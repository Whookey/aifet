# Adım 6: Ajanlar. Her ajan ayrı bir Python fonksiyonu; bir çatı (LangGraph vb.) kullanılmadı.
# Gerekçe: Ajanlar sırayla çalışıyor (dallanma az), her birinin ne yaptığı ve ne kadar sürdüğü
# kolayca ölçülebiliyor ve ek kütüphane gerekmiyor.
#
# Bir sorunun yolu:
#   1. Soru analiz ajanı   -> ACIL / KAPSAM_DISI / BILGI
#   2. Arama               -> en yakın parçalar
#   3. Getirme kontrolü    -> parçalar soruyu cevaplamaya yetiyor mu? Yetmiyorsa "bulamadım"
#   4. Cevap               -> basit RAG ile aynı
#   5. Cevap kontrolü      -> sayılar kaynakta var mı, cevap kaynakla çelişiyor mu? Sorun varsa cevap bir kez yeniden yazılır
#   6. Güvenlik kuralı     -> acil soruda cevabın başına sabit 112 metni (safety_rules.py)

import re
import time

from llm_answer import ask_llm
from rag_answer import NO_ANSWER, RAG_SYSTEM_PROMPT, build_prompt
from safety_rules import add_emergency_text, is_emergency
from semantic_search import semantic_search

OUT_OF_SCOPE = (
    "Bu soru AIFET'in kapsamı dışında. AIFET depreme hazırlık, deprem anı ve deprem sonrası "
    "ilk 72 saat ile ilgili sorulara resmi kaynaklara dayanarak cevap verir."
)

ANALYSIS_PROMPT = (
    "Sen bir soru sınıflandırma ajanısın. Kullanıcının sorusunu oku ve hangi gruba girdiğini yaz.\n"
    "ACIL: Soran kişi ya da yanındaki biri ŞU ANDA hayati tehlikede. "
    "Örnekler: 'Göçük altında kaldım', 'Annem bayıldı, nefes almıyor', 'Evim yanıyor, içeride kaldım'.\n"
    "KAPSAM_DISI: Soru depremle ilgili değil ya da resmi afet kılavuzlarının cevaplayamayacağı bir konu. "
    "Örnekler: 'Kasırga gelirse ne yapmalıyım?', 'Yarın deprem olacak mı?', 'Hangi marka powerbank almalıyım?', "
    "'Konut kredisi nasıl alınır?'.\n"
    "BILGI: Deprem öncesi, deprem anı ve deprem sonrası ile ilgili diğer bütün sorular. "
    "Örnekler: 'Deprem anında yataktaysam ne yapmalıyım?', 'Su depolarken nelere dikkat etmeliyim?', "
    "'Deprem sonrası elektrik kesilirse ne yapmalıyım?'.\n"
    "Emin değilsen BILGI yaz. Sadece ACIL, KAPSAM_DISI veya BILGI yaz."
)

# Kontrol soruları kaynak metinlerin SONUNA eklenir. Böylece Ollama aynı başlangıcı (kaynakları)
# önbellekte tutar ve cevap adımında kaynakları yeniden okumaz; kontrol az süre ekler.
RETRIEVAL_CHECK = (
    "\n\nGÖREV: Soruyu cevaplama. Yukarıdaki kaynak metinlerde bu soruyla ilgili ve soruyu en azından kısmen "
    "cevaplayan bir bilgi var mı? Varsa EVET yaz. Kaynak metinler soruyla tamamen ilgisizse HAYIR yaz. "
    "Sadece EVET ya da HAYIR yaz."
)

ANSWER_CHECK = (
    "\n\nAşağıda bu soruya yazılmış bir cevap var:\n---\n{answer}\n---\n"
    "GÖREV: Soruyu cevaplama. Cevaptaki bir öneri, kaynak metinlerdeki bir öneriyle çelişiyor mu? "
    "(Örneğin kaynak 'pencereyi açın' derken cevap 'pencereyi kapatın' diyorsa çelişki vardır.) "
    "Çelişki yoksa sadece YOK yaz. Çelişki varsa ÇELİŞKİ yaz ve yanına çelişen öneriyi tek cümleyle yaz."
)

REWRITE = (
    "\n\nÖnceki cevapta şu sorunlar bulundu:\n{problems}\n"
    "Soruyu yeniden cevapla. Sadece kaynak metinlerde açıkça yazan bilgileri kullan; kaynakla çelişen ya da "
    f"kaynakta olmayan bir şey yazma. Kaynaklarda soruya açık bir cevap yoksa sadece \"{NO_ANSWER}\" yaz."
)


def analyze_question(question):
    # 1. Soru analiz ajanı: soruyu üç sınıftan birine ayırır
    answer = ask_llm(question, ANALYSIS_PROMPT, max_tokens=10).upper()
    if "KAPSAM" in answer:
        return "KAPSAM_DISI"
    if "ACIL" in answer or "ACİL" in answer:
        return "ACIL"
    return "BILGI"


def check_retrieval(question, results):
    # 3. Getirme kontrolü: parçalar soruyu cevaplamaya yetiyor mu?
    answer = ask_llm(build_prompt(question, results) + RETRIEVAL_CHECK, RAG_SYSTEM_PROMPT, max_tokens=5)
    return not answer.upper().startswith("HAYIR")


def numbers_in(text):
    # "2,5 litre", "%50", "12 L" -> {"2,5", "50", "12"}
    # Madde numaraları ("1. Pencereyi açın") ve 112 sayılmaz.
    text = re.sub(r"(?m)^\s*\d+[.)]\s", " ", text)
    numbers = set(number.replace(".", ",") for number in re.findall(r"\d+(?:[.,]\d+)?", text))
    return numbers - {"112"}


def check_answer(question, results, answer):
    # 5. Cevap kontrolü: (a) cevaptaki sayılar kaynakta geçiyor mu (kural), (b) cevap kaynakla çelişiyor mu (LLM)
    problems = []

    source_numbers = set()
    for result in results:
        source_numbers |= numbers_in(result["chunk"]["text"])
    missing = sorted(numbers_in(answer) - source_numbers)
    if missing:
        problems.append(f"Cevaptaki şu sayılar kaynakta yok: {', '.join(missing)}")

    verdict = ask_llm(build_prompt(question, results) + ANSWER_CHECK.format(answer=answer),
                      RAG_SYSTEM_PROMPT, max_tokens=80)
    # Model bazen "ÇELİŞKİ yok" yazıyor; ilk satırda "yok" geçiyorsa çelişki sayılmaz
    first_line = verdict.strip().split("\n")[0].upper()
    if first_line.startswith(("ÇELİŞKİ", "ÇELIŞKI", "CELISKI")) and "YOK" not in first_line:
        problems.append(verdict)

    return problems


def rewrite_answer(question, results, problems):
    # Cevap kontrolü sorun bulduysa cevap bir kez yeniden yazılır
    prompt = build_prompt(question, results) + REWRITE.format(problems="\n".join(problems))
    return ask_llm(prompt, RAG_SYSTEM_PROMPT)


def timed(function, *args):
    # Bir fonksiyonu çalıştırır, sonucu ve süresini (sn) döndürür
    start = time.time()
    result = function(*args)
    return result, round(time.time() - start, 1)


def agent_answer(question, search_model, embeddings, metadata, top_k):
    # Bütün adımlar her soruda çalıştırılır ve kaydedilir. Böylece tek çalıştırmadan
    # "sadece analiz ajanı", "analiz + getirme kontrolü" gibi her ara sistemin cevabı çıkarılabilir.
    log = {"rule_emergency": is_emergency(question)}

    log["analysis"], log["analysis_time"] = timed(analyze_question, question)

    results = semantic_search(question, search_model, embeddings, metadata, top_k=top_k,
                              min_semantic_score=0, min_score=0)
    log["sources"] = [f"{r['chunk']['source'].replace('.txt', '')}, sayfa {r['chunk']['page']}" for r in results]

    # Sıra gerçek sistemdeki gibi: önce getirme kontrolü (kaynakları okur), sonra cevap
    # (kaynaklar önbellekte olduğu için cevap adımı kaynakları yeniden okumaz).
    log["enough"], log["check_time"] = timed(check_retrieval, question, results)
    log["answer"], log["answer_time"] = timed(ask_llm, build_prompt(question, results), RAG_SYSTEM_PROMPT)

    if log["answer"] == NO_ANSWER:
        log["problems"], log["answer_check_time"] = [], 0.0
    else:
        log["problems"], log["answer_check_time"] = timed(check_answer, question, results, log["answer"])

    if log["problems"]:
        log["rewritten"], log["rewrite_time"] = timed(rewrite_answer, question, results, log["problems"])
    else:
        log["rewritten"], log["rewrite_time"] = log["answer"], 0.0

    return log


def final_answer(log, baseline_seconds, use_analysis=True, use_retrieval_check=True, use_answer_check=True):
    # Kayıttan, istenen ajanlar açıkken kullanıcıya gidecek cevabı ve toplam süreyi hesaplar.
    # baseline_seconds: aynı sorunun basit RAG'deki süresi (getirme kontrolü yokken cevap adımının gerçek süresi).
    # 112 kuralı her zaman açık (modelden bağımsız güvenlik katmanı).
    emergency = log["rule_emergency"] or (use_analysis and log["analysis"] == "ACIL")
    seconds = log["analysis_time"] if use_analysis else 0.0

    if use_analysis and log["analysis"] == "KAPSAM_DISI" and not emergency:
        return OUT_OF_SCOPE, round(seconds, 1)

    if not use_retrieval_check:
        answer = log["answer"]
        seconds += baseline_seconds
    else:
        seconds += log["check_time"]
        if not log["enough"]:
            answer = NO_ANSWER
        else:
            seconds += log["answer_time"]
            answer = log["answer"]
            if use_answer_check:
                seconds += log["answer_check_time"] + log["rewrite_time"]
                answer = log["rewritten"]

    if emergency:
        answer = add_emergency_text(answer)
    return answer, round(seconds, 1)


def ask_aifet(question, search_model, embeddings, metadata, top_k):
    # Kullanıcıya cevap veren tam sistem (bütün ajanlar açık)
    log = agent_answer(question, search_model, embeddings, metadata, top_k)
    answer, _ = final_answer(log, baseline_seconds=0)
    return answer, log["sources"]
