"""
Vector Store — Retrieval-Augmented Intelligence (RAI)
Stores and retrieves intelligence using semantic search.
Uses ChromaDB with sentence-transformers embeddings.

Used for:
- Storing past intelligence reports for future reference
- Semantic CRM lookup (find similar past deals)
- Knowledge base for the reasoning agents
"""

import os
import json
from typing import List, Dict, Any, Optional
from pathlib import Path

VECTOR_STORE_PATH = Path(__file__).parent.parent / "data" / "vector_store"

try:
    import chromadb
    from chromadb.utils import embedding_functions
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False


class GTMVectorStore:
    """
    Vector store for GTM intelligence.
    Falls back to in-memory dict store if ChromaDB is not available.
    """

    def __init__(self):
        self._memory_store: List[Dict] = []

        if not CHROMA_AVAILABLE:
            print("[VectorStore] ChromaDB not available — using in-memory fallback")
            self.client = None
            self.collection = None
            return

        try:
            VECTOR_STORE_PATH.mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=str(VECTOR_STORE_PATH))
            ef = embedding_functions.DefaultEmbeddingFunction()
            self.collection = self.client.get_or_create_collection(
                name="gtm_intelligence",
                embedding_function=ef,
            )
            print(f"[VectorStore] ChromaDB initialized at {VECTOR_STORE_PATH}")
        except Exception as e:
            print(f"[VectorStore] ChromaDB init failed: {e} — using in-memory fallback")
            self.client = None
            self.collection = None

    def store_intelligence(
        self,
        company: str,
        intelligence_type: str,
        content: str,
        metadata: Optional[Dict] = None,
    ) -> str:
        """Store a piece of intelligence with metadata."""
        doc_id = f"{company}_{intelligence_type}_{len(self._memory_store)}"

        meta = {
            "company": company,
            "type": intelligence_type,
            **(metadata or {}),
        }

        if self.collection is not None:
            try:
                self.collection.add(
                    documents=[content],
                    metadatas=[meta],
                    ids=[doc_id],
                )
                return doc_id
            except Exception as e:
                print(f"[VectorStore] Store error: {e}")

        # Fallback
        self._memory_store.append({
            "id": doc_id,
            "content": content,
            "metadata": meta,
        })
        return doc_id

    def search_similar(
        self,
        query: str,
        n_results: int = 5,
        filter_company: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search for similar intelligence using semantic similarity."""

        if self.collection is not None:
            try:
                where = {"company": filter_company} if filter_company else None
                results = self.collection.query(
                    query_texts=[query],
                    n_results=n_results,
                    where=where,
                )
                docs = results.get("documents", [[]])[0]
                metas = results.get("metadatas", [[]])[0]
                return [
                    {"content": doc, "metadata": meta}
                    for doc, meta in zip(docs, metas)
                ]
            except Exception as e:
                print(f"[VectorStore] Search error: {e}")

        # Fallback: simple keyword match
        query_lower = query.lower()
        matches = [
            item for item in self._memory_store
            if query_lower in item["content"].lower()
            or (filter_company and filter_company.lower() in item["metadata"].get("company", "").lower())
        ]
        return matches[:n_results]

    def store_final_report(self, company: str, report: str, metadata: Optional[Dict] = None):
        """Store a completed intelligence report for future retrieval."""
        return self.store_intelligence(
            company=company,
            intelligence_type="final_report",
            content=report,
            metadata=metadata,
        )

    def get_past_reports(self, company: str) -> List[Dict]:
        """Retrieve all past reports for a company."""
        return self.search_similar(
            query=f"sales intelligence report for {company}",
            filter_company=company,
            n_results=10,
        )


# Singleton
_store = None


def get_vector_store() -> GTMVectorStore:
    global _store
    if _store is None:
        _store = GTMVectorStore()
    return _store
