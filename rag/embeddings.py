from typing import List

from sentence_transformers import SentenceTransformer


_EMBED_MODEL = None


def _get_model():
    global _EMBED_MODEL
    if _EMBED_MODEL is None:
        _EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBED_MODEL


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Return dense embeddings for a list of texts."""
    model = _get_model()
    emb = model.encode(texts, show_progress_bar=False)
    return emb.tolist()
