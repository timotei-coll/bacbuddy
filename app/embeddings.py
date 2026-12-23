"""Semantic-search embeddings, local by default (no API, no cost, works offline).

Settings in .env (all optional):
    EMBED_PROVIDER=local     local | api | none
    EMBED_MODEL=...          local default: Qwen/Qwen3-Embedding-0.6B-Q (runs on CPU via ONNX)
    EMBED_CACHE_DIR=...      where the local model is downloaded (default: .cache/fastembed)

With EMBED_PROVIDER=api the vectors come from AI_BASE_URL/embeddings instead.
index/vectors_meta.json records which model built index/vectors.npy, so a query is never
compared against vectors from a different model.
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

from app import llm

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
META_FILE = ROOT / "index" / "vectors_meta.json"

PROVIDER = (os.getenv("EMBED_PROVIDER") or "local").strip().lower()
_DEFAULT_MODEL = {"local": "Qwen/Qwen3-Embedding-0.6B-Q", "api": os.getenv("INFERENCE_EMBED_MODEL", "")}
MODEL = os.getenv("EMBED_MODEL") or _DEFAULT_MODEL.get(PROVIDER, "")
CACHE_DIR = os.getenv("EMBED_CACHE_DIR") or str(ROOT / ".cache" / "fastembed")
# Qwen3-Embedding is instruction-tuned: queries get a task description, documents don't.
QUERY_INSTRUCT = "Instruct: Given a student's question about the Romanian Baccalaureate exam, " \
                 "retrieve official curriculum, exam or grading-scheme passages that answer it\nQuery: "

_local_model = None


def enabled() -> bool:
    return PROVIDER in ("local", "api") and bool(MODEL)


def describe() -> str:
    return f"{PROVIDER}:{MODEL}" if enabled() else "dezactivat"


def _local():
    global _local_model
    if _local_model is None:
        from fastembed import TextEmbedding
        _local_model = TextEmbedding(model_name=MODEL, cache_dir=CACHE_DIR)
    return _local_model


def _embed(texts: list) -> list:
    if not enabled():
        raise llm.LLMError("Embeddings dezactivate (EMBED_PROVIDER/EMBED_MODEL)")
    if PROVIDER == "api":
        return llm.embed(texts, MODEL)
    try:
        return [v.tolist() for v in _local().embed(texts, batch_size=8)]
    except Exception as exc:  # model download or ONNX runtime problems
        raise llm.LLMError(f"Embeddings locale indisponibile: {exc}") from exc


def embed_documents(texts: list) -> list:
    return _embed(texts)


def embed_query(text: str) -> list:
    return _embed([QUERY_INSTRUCT + text])[0]


def save_meta(dim: int) -> None:
    META_FILE.write_text(json.dumps({"model": describe(), "dim": dim}), encoding="utf-8")


def vectors_match() -> bool:
    """True if index/vectors.npy was built with the configured model.

    Vectors from before vectors_meta.json existed are accepted only for the API setup
    they were made with (the old Vultr qwen3-embedding-4b index)."""
    if not enabled():
        return False
    if not META_FILE.exists():
        return PROVIDER == "api"
    try:
        return json.loads(META_FILE.read_text(encoding="utf-8")).get("model") == describe()
    except ValueError:
        return False
