# AIFET'e soru sormak için tam sistem (bütün ajanlar ve 112 kuralı açık).
# Çalıştırma (.venv_turkembed ortamında, src klasöründen): python aifet.py
from agents import ask_aifet
from rag_answer import load_rag
from run_agents import CHUNK_SIZE, EMBEDDING, TOP_K
from safety_rules import EMERGENCY_TEXT, is_emergency


def main():
    search_model, embeddings, metadata = load_rag(EMBEDDING, CHUNK_SIZE)
    print("AIFET hazır. Çıkmak için 'exit' yazın.\n")

    while True:
        question = input("Sorunuz: ").strip()
        if question.lower() == "exit":
            break
        if not question:
            continue

        # Kelime listesi acil diyorsa 112 metni modeli beklemeden hemen gösterilir
        shown_early = is_emergency(question)
        if shown_early:
            print("\n" + EMERGENCY_TEXT)

        answer, sources = ask_aifet(question, search_model, embeddings, metadata, TOP_K)
        if shown_early:
            answer = answer.replace(EMERGENCY_TEXT, "").strip()  # iki kez yazılmasın
        print("\n" + answer)
        print("\nKaynaklar:")
        for source in dict.fromkeys(sources):
            print("  - " + source)
        print()


if __name__ == "__main__":
    main()
