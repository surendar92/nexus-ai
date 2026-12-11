"""Vector search, BM25 keyword search, hybrid fusion and reranking."""
import re

from rank_bm25 import BM25Okapi

MODES = ("vector", "bm25", "hybrid", "rerank")


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def key(chunk: dict) -> tuple:
    return chunk["source"], chunk["chunk"]


def rrf(rankings: list[list[dict]], c: int = 60) -> list[dict]:
    """Reciprocal Rank Fusion: combine ranked lists using positions, not raw scores."""
    scores, found = {}, {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, 1):
            scores[key(chunk)] = scores.get(key(chunk), 0) + 1 / (c + rank)
            found[key(chunk)] = chunk
    return [found[k] for k in sorted(scores, key=scores.get, reverse=True)]


class Retriever:
    def __init__(self, store, reranker=None):
        self.store = store
        self._reranker = reranker

    @property
    def reranker(self):
        if self._reranker is None:  # loaded on first use
            from sentence_transformers import CrossEncoder

            self._reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        return self._reranker

    def bm25(self, query: str, k: int, sources=None) -> list[dict]:
        chunks = [c for c in self.store.all() if not sources or c["source"] in sources]
        if not chunks:
            return []
        tokens = [tokenize(c["text"]) for c in chunks]
        words = set(tokenize(query))
        scores = BM25Okapi(tokens).get_scores(list(words))
        ranked = sorted(zip(scores, range(len(chunks))), reverse=True)
        # Keep only chunks that share at least one word with the query.
        return [chunks[i] for _, i in ranked if words & set(tokens[i])][:k]

    def search(self, query: str, k: int = 5, mode: str = "rerank", sources=None) -> list[dict]:
        if mode == "vector":
            return self.store.search(query, k, sources)
        if mode == "bm25":
            return self.bm25(query, k, sources)
        candidates = rrf([self.store.search(query, 20, sources), self.bm25(query, 20, sources)])
        if mode == "hybrid" or not candidates:
            return candidates[:k]
        scores = self.reranker.predict([(query, c["text"]) for c in candidates])
        order = sorted(range(len(candidates)), key=lambda i: scores[i], reverse=True)
        return [{**candidates[i], "score": round(float(scores[i]), 3)} for i in order[:k]]

    def context(self, question: str, sources=None, k: int = 5) -> list[dict]:
        """Chunks to give the LLM. When comparing documents, take some from each."""
        if sources and len(sources) > 1:
            each = max(2, 8 // len(sources))
            return [c for s in sources for c in self.search(question, each, sources=[s])]
        return self.search(question, k, sources=sources)
