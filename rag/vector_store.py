from typing import List, Tuple
import numpy as np


class SimpleInMemoryVectorStore:
    """A tiny in-memory vector store for RAG demos.

    Not intended for production. Stores (id, text, embedding) tuples and
    performs cosine-similarity nearest neighbor search.
    """

    def __init__(self):
        self._ids: List[str] = []
        self._texts: List[str] = []
        self._embeddings: List[List[float]] = []

    def add(self, id: str, text: str, embedding: List[float]):
        self._ids.append(id)
        self._texts.append(text)
        self._embeddings.append(embedding)

    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        if np.linalg.norm(a) == 0 or np.linalg.norm(b) == 0:
            return 0.0
        return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

    def query(self, embedding: List[float], top_k: int = 3) -> List[Tuple[str, str, float]]:
        if len(self._embeddings) == 0:
            return []
        vec = np.array(embedding)
        embs = np.array(self._embeddings)
        sims = np.dot(embs, vec) / (np.linalg.norm(embs, axis=1) * (np.linalg.norm(vec) + 1e-12))
        idx = np.argsort(-sims)[:top_k]
        results = []
        for i in idx:
            results.append((self._ids[i], self._texts[i], float(sims[i])))
        return results

    def all_texts(self) -> List[str]:
        return list(self._texts)
