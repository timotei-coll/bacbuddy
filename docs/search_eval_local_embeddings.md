# Local search vs. the old API search (23 Dec 2026)

**Why:** BacBuddy moved off Vultr. Semantic search used `qwen3-embedding-4b` through the Vultr API;
it now runs `Qwen3-Embedding-0.6B` (quantized, ONNX) on the server itself: no API key, no cost per search.
A smaller model can find worse passages, so I checked before switching.

**How:** `python -m app.eval_search` on 16 fixed questions (8 Math, 8 CS, 2 of them in English),
semantic part only (no LLM query rewriting), top 6 passages each, same 316 text chunks for both models.

## Results

| | Old (Vultr API, 4B) | New (local, 0.6B) |
|---|---|---|
| Passages in common (top 6) | | **3.6 / 6 on average** |
| Same first passage | | 7 / 16 questions |
| Query time | network call | under 1 s on CPU after the model loads |
| Building the full index | ~1 min | ~17 min on a laptop CPU (only when the documents change) |
| Cost | per request | 0 |

Reading the differing results by hand:

- **Most questions:** same pages, different order (e.g. monotonicity, bijective functions, oblique asymptotes, strings).
- **New is better:** "What is backtracking?" → the curriculum page instead of an unrelated exam item.
- **Old is better:** grading questions ("how many points is the derivative worth?", "how is a recursive subprogram graded?") → the old model ranked grading schemes (bareme) higher.
- **Both weak:** "how do I compute a 3×3 determinant?" → both return mostly unrelated barem lines (formulas in the PDFs are scrambled by text extraction).

## Mitigation and end-to-end check

The full pipeline is hybrid (BM25 keywords + embeddings + LLM query rewriting), and questions about grading
always pull extra barem passages. End-to-end with the local model, "Cum se punctează un subprogram recursiv?"
returned the exact barem breakdown (2p header, 6p logic, 1p return, 1p locals) cited from the 2026 grading schemes.

**Decision:** switch to local search. It is roughly as good, free, and keeps BacBuddy independent of any provider.
Grading-scheme ranking is the known weak spot to watch.
