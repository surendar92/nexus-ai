"""Compare search modes. Start the server first, upload your documents, then run this."""
import json
import time
from pathlib import Path

import httpx

questions = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))
URL = "http://127.0.0.1:8000/api/search"

httpx.get(URL, params={"q": "warm up"}, timeout=600).raise_for_status()  # load the reranker

print(f"{'mode':8} {'Recall@5':>9} {'MRR':>6} {'ms/query':>9}")
for mode in ("vector", "bm25", "hybrid", "rerank"):
    found, reciprocal, seconds = 0, 0.0, 0.0
    for q in questions:
        start = time.perf_counter()
        res = httpx.get(URL, params={"q": q["question"], "k": 5, "mode": mode}, timeout=300)
        seconds += time.perf_counter() - start
        res.raise_for_status()
        # One relevant page per question, so Recall@5 is 1 if it appears and 0 if not.
        for rank, hit in enumerate(res.json(), 1):
            if hit["source"] == q["source"] and hit["page"] == q["page"]:
                found += 1
                reciprocal += 1 / rank
                break
    n = len(questions)
    print(f"{mode:8} {found / n:9.2f} {reciprocal / n:6.2f} {seconds / n * 1000:9.0f}")
