"""Tool: query the vector DB for similar past incidents."""
from vector_store.chroma_store import IncidentVectorStore

_store = None


def _get_store():
    global _store
    if _store is None:
        _store = IncidentVectorStore()
        _store.index_incidents()
    return _store


def find_similar_incidents(query: str, k: int = 3):
    return _get_store().query(query, k=k)
