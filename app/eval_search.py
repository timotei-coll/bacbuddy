"""Compare semantic search quality between two embedding setups on fixed test questions.

Usage:
    python -m app.eval_search save OUT.json      # top results with the current setup
    python -m app.eval_search compare A.json B.json

Only the semantic part is tested (no LLM query rewriting), so the comparison
isolates the embedding model. No answers are generated, so it costs nothing extra.
"""
import json
import sys

QUESTIONS = [
    ("Cum se puncteaza studiul monotoniei unei functii?", "matematica"),
    ("Ce este o functie bijectiva?", "matematica"),
    ("Cum calculez determinantul unei matrice de ordin 3?", "matematica"),
    ("Cand o functie are asimptota oblica?", "matematica"),
    ("Cum se calculeaza aria unei suprafete plane cu integrala?", "matematica"),
    ("Ce trebuie sa stiu despre legi de compozitie si grupuri?", "matematica"),
    ("Cum rezolv o ecuatie exponentiala?", "matematica"),
    ("How many points is the derivative question worth in the grading scheme?", "matematica"),
    ("Ce algoritmi de sortare trebuie sa stiu pentru bac?", "informatica"),
    ("Cum se puncteaza un subprogram recursiv?", "informatica"),
    ("Ce este backtracking si cand se foloseste?", "informatica"),
    ("Cum citesc date dintr-un fisier text in C++?", "informatica"),
    ("Ce este un graf neorientat conex?", "informatica"),
    ("Cum se lucreaza cu siruri de caractere in C++?", "informatica"),
    ("What is binary search and is it in the curriculum?", "informatica"),
    ("Cum se puncteaza declararea corecta a variabilelor?", "informatica"),
]
K = 6


def save(out_path: str) -> None:
    from app import rag
    from app.search import vector_search
    if rag.VECTORS is None:
        sys.exit("Nu există vectori potriviți pentru modelul curent; rulează întâi: python -m app.ingest")
    results = {"model": rag.embeddings.describe(), "questions": []}
    for question, subject in QUESTIONS:
        qvec = rag.embeddings.embed_query(question)
        hits = vector_search(rag.VECTORS, rag.INDEX.chunks, qvec, k=K, subject=subject)
        results["questions"].append({
            "question": question,
            "hits": [{"id": h["id"], "label": h["label"], "page": h["page"],
                      "text": h["text"][:160].replace("\n", " ")} for h in hits],
        })
        print(f"✓ {question}")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print(f"Salvat: {out_path} ({results['model']})")


def compare(path_a: str, path_b: str) -> None:
    a = json.load(open(path_a, encoding="utf-8"))
    b = json.load(open(path_b, encoding="utf-8"))
    print(f"A = {a['model']}\nB = {b['model']}\n")
    total = 0
    for qa, qb in zip(a["questions"], b["questions"]):
        ids_a = {h["id"] for h in qa["hits"]}
        ids_b = {h["id"] for h in qb["hits"]}
        common = len(ids_a & ids_b)
        top_same = qa["hits"][:1] and qb["hits"][:1] and qa["hits"][0]["id"] == qb["hits"][0]["id"]
        total += common
        print(f"{common}/{K} comune, primul {'la fel' if top_same else 'diferit'} | {qa['question']}")
    print(f"\nÎn medie: {total / len(a['questions']):.1f} din {K} rezultate comune")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "save":
        save(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "compare":
        compare(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
