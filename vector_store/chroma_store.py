"""ChromaDB wrapper to index and query historical incidents (the RAG store).

Resilient design:
- Fix macOS Homebrew-Python SSL by pointing every HTTP client at certifi's CA bundle.
- Try sentence-transformers (semantic embeddings).
- If the model can't be downloaded (offline / firewall / SSL), fall back to a
  local TF-IDF embedder so the demo still runs end-to-end.
"""
import os
import json

# ---- 1. Fix macOS SSL BEFORE any HuggingFace / httpx import ----------------
try:
    import certifi
    _CA = certifi.where()
    os.environ.setdefault("SSL_CERT_FILE", _CA)
    os.environ.setdefault("REQUESTS_CA_BUNDLE", _CA)
    os.environ.setdefault("CURL_CA_BUNDLE", _CA)
except Exception:
    pass

import chromadb
from chromadb.api.types import Documents, Embeddings, EmbeddingFunction

from config import VECTOR_DB_PATH, COLLECTION_NAME, INCIDENTS_PATH


# ---- 2. Pick the best embedder available -----------------------------------
def _build_embedder() -> EmbeddingFunction:
    """Try sentence-transformers; on any failure use a TF-IDF fallback."""
    try:
        from chromadb.utils import embedding_functions
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        # Force a tiny call to surface network/SSL errors NOW, not later
        ef(["warmup"])
        print("✅ Using SentenceTransformer embeddings (all-MiniLM-L6-v2)")
        return ef
    except Exception as e:
        print(
            f"⚠️  SentenceTransformer unavailable ({type(e).__name__}); "
            "falling back to local TF-IDF embedder."
        )
        return TfidfEmbeddingFunction()


class TfidfEmbeddingFunction(EmbeddingFunction):
    """Tiny fully-offline embedder using scikit-learn TF-IDF.

    Not as semantic as a transformer, but perfectly good for a small KB demo.
    """

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer
        # We fit on the historical incidents once
        with open(INCIDENTS_PATH) as f:
            incidents = json.load(f)
        corpus = [
            f"{i['title']} {i['summary']} {' '.join(i['tags'])}" for i in incidents
        ]
        self.vec = TfidfVectorizer(stop_words="english").fit(corpus)

    def __call__(self, input: Documents) -> Embeddings:
        mat = self.vec.transform(input).toarray()
        return mat.tolist()


# ---- 3. The vector store ---------------------------------------------------
class IncidentVectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=VECTOR_DB_PATH)
        self.embedder = _build_embedder()
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embedder,
        )

    def index_incidents(self):
        """Load historical incidents JSON and embed them once."""
        if self.collection.count() > 0:
            return  # already indexed

        with open(INCIDENTS_PATH, "r") as f:
            incidents = json.load(f)

        docs, metas, ids = [], [], []
        for inc in incidents:
            text = f"{inc['title']}. {inc['summary']}. Tags: {', '.join(inc['tags'])}"
            docs.append(text)
            metas.append({"id": inc["id"], "title": inc["title"]})
            ids.append(inc["id"])

        self.collection.add(documents=docs, metadatas=metas, ids=ids)

    def query(self, query_text: str, k: int = 3):
        """Return top-k semantically similar past incidents."""
        results = self.collection.query(query_texts=[query_text], n_results=k)
        hits = []
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            hits.append({"id": meta["id"], "title": meta["title"], "text": doc})
        return hits
