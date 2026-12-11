"""Embed chunks and search them with Qdrant (local mode, no server needed)."""
import threading
import uuid

from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer

COLLECTION = "chunks"


class Store:
    def __init__(self, path: str = "data/qdrant", model=None):
        self.model = model or SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.client = QdrantClient(path=path)
        self.lock = threading.RLock()  # local Qdrant is not safe across threads
        self._cache = None
        if not self.client.collection_exists(COLLECTION):
            size = len(self.model.encode("test"))
            self.client.create_collection(
                COLLECTION,
                vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE),
            )

    def add(self, chunks: list[dict]) -> None:
        if not chunks:
            return
        vectors = self.model.encode([c["text"] for c in chunks], normalize_embeddings=True)
        # The id depends on file name + chunk number, so re-uploading overwrites.
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{c['source']}:{c['chunk']}")),
                vector=v.tolist(),
                payload=c,
            )
            for c, v in zip(chunks, vectors)
        ]
        with self.lock:
            self.delete(chunks[0]["source"])  # drop stale chunks from an older version
            self.client.upsert(COLLECTION, points=points)
            self._cache = None

    def delete(self, source: str) -> None:
        with self.lock:
            self.client.delete(
                COLLECTION,
                points_selector=models.FilterSelector(filter=self._filter([source])),
            )
            self._cache = None

    def all(self) -> list[dict]:
        """Every stored chunk (cached until documents change)."""
        with self.lock:
            if self._cache is None:
                self._cache, offset = [], None
                while True:
                    points, offset = self.client.scroll(COLLECTION, limit=256, offset=offset)
                    self._cache += [p.payload for p in points]
                    if offset is None:
                        break
            return self._cache

    def search(self, query: str, k: int = 5, sources: list[str] | None = None) -> list[dict]:
        vector = self.model.encode(query, normalize_embeddings=True).tolist()
        with self.lock:
            hits = self.client.query_points(
                COLLECTION,
                query=vector,
                limit=k,
                query_filter=self._filter(sources) if sources else None,
            ).points
        return [{**h.payload, "score": round(h.score, 3)} for h in hits]

    @staticmethod
    def _filter(sources: list[str]) -> models.Filter:
        match = models.FieldCondition(key="source", match=models.MatchAny(any=sources))
        return models.Filter(must=[match])
