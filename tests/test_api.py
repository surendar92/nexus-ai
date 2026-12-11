"""API tests with stand-in models, so they run without downloads or Ollama."""
import hashlib
import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import llm, main, retrieval, store


class FakeEmbedder:
    def __init__(self, *args, **kwargs):
        pass

    def encode(self, x, **kwargs):
        def one(text):
            v = np.zeros(64)
            for w in retrieval.tokenize(text):
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1
            return v / (np.linalg.norm(v) or 1)

        return one(x) if isinstance(x, str) else np.array([one(t) for t in x])


class FakeReranker:
    def predict(self, pairs):
        return [len(set(retrieval.tokenize(q)) & set(retrieval.tokenize(t))) for q, t in pairs]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(store, "SentenceTransformer", FakeEmbedder)
    monkeypatch.setattr(retrieval.Retriever, "reranker", FakeReranker())
    monkeypatch.setattr(llm, "stream_answer", lambda q, c: iter(["Answer ", "[1]"]))
    with TestClient(main.app) as c:
        yield c


def add(client, name, text):
    return client.post("/api/documents", files={"file": (name, text.encode())})


def test_upload_search_delete(client):
    assert add(client, "gnn.txt", "graph neural networks pass messages").status_code == 200
    assert add(client, "food.md", "cook pasta in salted water").status_code == 200
    for mode in retrieval.MODES:
        hits = client.get("/api/search", params={"q": "graph networks", "mode": mode}).json()
        assert hits[0]["source"] == "gnn.txt", mode
    assert len(client.get("/api/documents").json()) == 2
    client.delete("/api/documents/gnn.txt")
    assert [d["filename"] for d in client.get("/api/documents").json()] == ["food.md"]


def test_ask_streams_sources_then_answer(client):
    add(client, "a.txt", "alpha beta")
    add(client, "b.txt", "alpha gamma")
    res = client.post("/api/ask", json={"question": "alpha?", "sources": ["a.txt", "b.txt"]})
    events = [json.loads(line) for line in res.text.splitlines()]
    assert {s["source"] for s in events[0]["sources"]} == {"a.txt", "b.txt"}
    assert "".join(e["text"] for e in events[1:]) == "Answer [1]"


def test_bad_uploads(client):
    assert add(client, "x.exe", "x").status_code == 400
    assert add(client, "empty.txt", "").status_code == 422
