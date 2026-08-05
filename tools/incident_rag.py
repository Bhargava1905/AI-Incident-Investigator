"""Thread-safe adapter for historical incident retrieval."""

from functools import lru_cache
from threading import RLock

from config import get_settings
from vector_store.chroma_store import IncidentVectorStore

_store_lock = RLock()


@lru_cache(maxsize=1)
def _get_store() -> IncidentVectorStore:
    with _store_lock:
        store = IncidentVectorStore()
        store.sync_incidents()
        return store


def find_similar_incidents(query: str, k: int | None = None) -> list[dict]:
    settings = get_settings()
    with _store_lock:
        return _get_store().query(query, k=k or settings.rag_top_k)
