import json
import shutil
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import llm
from .ingest import SUPPORTED, ingest
from .retrieval import MODES, Retriever
from .store import Store

UPLOADS = Path("data/uploads")
FRONTEND = Path("frontend/dist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    UPLOADS.mkdir(parents=True, exist_ok=True)
    app.state.store = Store()
    app.state.retriever = Retriever(app.state.store)
    yield
    app.state.store.client.close()


app = FastAPI(title="Nexus AI", lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    sources: list[str] = []


def safe_name(name: str) -> str:
    return Path(name.replace("\\", "/")).name  # strip any folder parts


# Plain `def` so FastAPI runs the slow parsing/embedding work in a thread.
@app.post("/api/documents")
def upload(file: UploadFile):
    name = safe_name(file.filename or "")
    if Path(name).suffix.lower() not in SUPPORTED:
        raise HTTPException(400, f"Supported types: {', '.join(sorted(SUPPORTED))}")
    path = UPLOADS / name
    with path.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    try:
        chunks = ingest(path, name)
    except Exception as exc:
        raise HTTPException(422, f"Could not read file: {exc}")
    if not chunks:
        raise HTTPException(422, "No text found (is it a scanned PDF?)")
    app.state.store.add(chunks)
    return {"filename": name, "chunks": len(chunks)}


@app.get("/api/documents")
def documents():
    counts = Counter(c["source"] for c in app.state.store.all())
    return [{"filename": n, "chunks": c} for n, c in sorted(counts.items())]


@app.delete("/api/documents/{name}")
def delete(name: str):
    name = safe_name(name)
    app.state.store.delete(name)
    (UPLOADS / name).unlink(missing_ok=True)
    return {"deleted": name}


@app.get("/api/files/{name}")
def original(name: str):
    path = UPLOADS / safe_name(name)
    if not path.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(path, content_disposition_type="inline", filename=path.name)


@app.get("/api/search")
def search(q: str, k: int = Query(5, ge=1, le=20), mode: str = "rerank"):
    if mode not in MODES:
        raise HTTPException(400, f"mode must be one of {MODES}")
    return app.state.retriever.search(q, k, mode)


@app.post("/api/ask")
def ask(body: Question):
    chunks = app.state.retriever.context(body.question, body.sources or None)

    def events():
        def line(**data):
            return json.dumps(data) + "\n"

        yield line(type="sources", sources=chunks)
        if not chunks:
            yield line(type="token", text="Upload a document first.")
            return
        try:
            for token in llm.stream_answer(body.question, chunks):
                yield line(type="token", text=token)
        except Exception as exc:
            yield line(type="error", text=f"Ollama request failed: {exc}")

    return StreamingResponse(events(), media_type="application/x-ndjson")


# In production (Docker) FastAPI also serves the built React app.
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
