"""Versioned and idempotent Chroma store for historical incident retrieval."""

import logging
import re
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from config import get_settings
from data_access import DataSourceError, load_json, require_list

logger = logging.getLogger(__name__)


class LocalHashingEmbeddingFunction(EmbeddingFunction):
    """Stateless offline lexical embeddings with a stable vector dimension."""

    def __init__(self, dimensions: int = 384) -> None:
        from sklearn.feature_extraction.text import HashingVectorizer

        self._vectorizer = HashingVectorizer(
            n_features=dimensions,
            alternate_sign=False,
            norm="l2",
            stop_words="english",
        )
        self._dimensions = dimensions

    @staticmethod
    def name() -> str:
        return "incident-local-hashing-v1"

    def get_config(self) -> dict[str, Any]:
        return {"dimensions": self._dimensions}

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "LocalHashingEmbeddingFunction":
        return LocalHashingEmbeddingFunction(dimensions=int(config["dimensions"]))

    def __call__(self, input: Documents) -> Embeddings:
        return self._vectorizer.transform(input).toarray().tolist()


def build_embedder() -> EmbeddingFunction:
    settings = get_settings()
    if settings.embedding_provider == "local-hashing":
        logger.info("embedding_provider_selected", extra={"status": "local-hashing"})
        return LocalHashingEmbeddingFunction()

    from chromadb.utils import embedding_functions

    logger.info(
        "embedding_provider_selected",
        extra={"status": "sentence-transformers"},
    )
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.embedding_model
    )


class IncidentVectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        settings.vector_db_path.mkdir(parents=True, exist_ok=True)
        provider_suffix = re.sub(r"[^a-z0-9_-]", "-", settings.embedding_provider)
        collection_name = f"{settings.collection_name}_{provider_suffix}"
        self._settings = settings
        self.client = chromadb.PersistentClient(path=str(settings.vector_db_path))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=build_embedder(),
            metadata={"hnsw:space": "cosine"},
        )

    def sync_incidents(self) -> None:
        """Upsert current records and remove stale records from the collection."""
        incidents = require_list(
            load_json(self._settings.incidents_path), self._settings.incidents_path
        )
        docs: list[str] = []
        metas: list[dict[str, str]] = []
        ids: list[str] = []
        for incident in incidents:
            try:
                incident_id = str(incident["id"])
                title = str(incident["title"])
                summary = str(incident["summary"])
                tags = [str(tag) for tag in incident.get("tags", [])]
            except KeyError as exc:
                raise DataSourceError(
                    f"historical incident is missing required field {exc.args[0]}"
                ) from exc
            ids.append(incident_id)
            docs.append(f"{title}. {summary}. Tags: {', '.join(tags)}")
            metas.append({"id": incident_id, "title": title})

        if ids:
            self.collection.upsert(documents=docs, metadatas=metas, ids=ids)
        existing = set(self.collection.get(include=[]).get("ids", []))
        stale_ids = list(existing.difference(ids))
        if stale_ids:
            self.collection.delete(ids=stale_ids)
        logger.info("incident_index_synced", extra={"status": f"{len(ids)} records"})

    def query(self, query_text: str, k: int = 3) -> list[dict]:
        query_text = query_text.strip()
        count = self.collection.count()
        if not query_text or count == 0:
            return []
        results = self.collection.query(query_texts=[query_text], n_results=min(k, count))
        documents = results.get("documents") or [[]]
        metadatas = results.get("metadatas") or [[]]
        distances = results.get("distances") or [[]]
        return [
            {
                "id": meta["id"],
                "title": meta["title"],
                "text": document,
                "distance": distance,
            }
            for document, meta, distance in zip(
                documents[0], metadatas[0], distances[0], strict=False
            )
        ]
