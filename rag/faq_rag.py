from typing import List, Optional
import os
from pathlib import Path

from .embeddings import embed_texts
from .vector_store import SimpleInMemoryVectorStore


_STORE: Optional[SimpleInMemoryVectorStore] = None


def _load_knowledge_source() -> List[str]:
    """Load FAQ/knowledge snippets from rag/knowledge.txt if present, else use defaults."""
    base = Path(__file__).parent
    kb_path = base / "knowledge.txt"
    if kb_path.exists():
        return [s.strip() for s in kb_path.read_text(encoding="utf-8").splitlines() if s.strip()]

    # sensible defaults for a medical scheduling assistant
    return [
        "We accept most major insurance plans including Aetna, Blue Cross, Cigna, and UnitedHealthcare.",
        "Cancellation policy: appointments can be canceled up to 24 hours in advance without penalty.",
        "New patients should arrive 15 minutes early to fill paperwork.",
        "Telehealth visits are available for follow-ups and some consults; insurance coverage varies.",
        "Typical appointment durations: 15 minutes for quick check-ins, 30 minutes for standard visits, 60 minutes for extended consults.",
    ]


def _ensure_store():
    global _STORE
    if _STORE is not None:
        return _STORE
    texts = _load_knowledge_source()
    embeddings = embed_texts(texts)
    store = SimpleInMemoryVectorStore()
    for i, (t, e) in enumerate(zip(texts, embeddings)):
        store.add(f"kb_{i}", t, e)
    _STORE = store
    return _STORE


def retrieve(query: str, top_k: int = 3) -> List[dict]:
    """Return top-k knowledge snippets with scores for the given query."""
    store = _ensure_store()
    q_emb = embed_texts([query])[0]
    hits = store.query(q_emb, top_k=top_k)
    return [{"id": h[0], "text": h[1], "score": h[2]} for h in hits]


def retrieve_insurance_info(query: str) -> str:
    """Retrieve insurance/policy info for the given query and return as formatted string.
    
    This is the function called by the agent's tool.
    """
    store = _ensure_store()
    q_emb = embed_texts([query])[0]
    hits = store.query(q_emb, top_k=3)
    if not hits:
        return "No relevant insurance or policy information found. Please call the clinic at (555) 123-4567 for details."
    
    # Format as numbered list
    results = []
    for i, (_, text, score) in enumerate(hits, 1):
        results.append(f"{i}. {text}")
    return "\n".join(results)
