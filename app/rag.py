"""RAG over data/faq.md: search finds the closest entries, the model picks the one that answers.

The agent then reads out the written answer word for word, so it can never invent a price.
"""
from functools import lru_cache

from langchain_core.vectorstores import InMemoryVectorStore

from app.config import ROOT
from app.llm import embedding_model, pick_entry


@lru_cache
def store() -> InMemoryVectorStore:
    text = (ROOT / "data/faq.md").read_text(encoding="utf-8")
    vectors = InMemoryVectorStore(embedding_model())
    vectors.add_texts([part.strip() for part in text.split("## ") if part.strip()])
    return vectors


def ask(question: str) -> str | None:
    """Return the written answer, or None if the FAQ does not have it."""
    found = [doc.page_content.split("\n", 1) for doc in store().similarity_search(question, k=3)]
    picked = pick_entry([" ".join(entry) for entry in found], question)
    return found[picked][1].strip() if picked >= 0 else None
