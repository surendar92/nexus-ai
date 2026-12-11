# Nexus AI

Ask questions about your own documents and get answers with citations.
Stack: FastAPI, Qdrant (local), BM25, Sentence Transformers, cross-encoder, Ollama + Qwen, React.

## Run on Windows (PowerShell)
Needs Python 3.12, Node.js LTS and Ollama.

    ollama pull qwen3:4b

Terminal 1 (backend), from the project folder:

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m uvicorn app.main:app --reload --reload-dir app

Terminal 2 (frontend):

    cd frontend
    npm.cmd install
    npm.cmd run dev

Open http://localhost:5173. The API docs are at http://localhost:8000/docs.

## Test
    .venv\Scripts\python -m pip install -r requirements-dev.txt
    .venv\Scripts\python -m pytest

## Evaluate
Upload your documents, put 15-20 real questions in `eval/questions.json`, keep the backend
running, then:

    .venv\Scripts\python eval\evaluate.py

## Docker
    docker compose up -d --build
    docker compose exec ollama ollama pull qwen3:4b

Open http://localhost:8000.

## How it works
Upload -> extract text -> 180-word chunks (30 overlap) -> embeddings in Qdrant.
Question -> vector + BM25 search -> reciprocal rank fusion -> rerank -> Qwen answers from those passages.

## Limits
No OCR, login or chat memory (each question is answered on its own). One server process only.
Citations are written by the model, so check them against the passage.
