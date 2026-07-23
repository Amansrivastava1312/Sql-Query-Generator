# src/schema_retriever.py
import chromadb
from chromadb.utils import embedding_functions
from src.config import CHROMA_DIR, COLLECTION_NAME, EMBED_MODEL, TOP_K_TABLES


class SchemaRetriever:
    """Retrieve the most relevant tables for a question (RAG)."""

    def __init__(self):
        self.client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBED_MODEL
        )
        self.collection = self.client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embed_fn,
        )

    def retrieve(self, question: str, k: int = TOP_K_TABLES):
        n = min(k, self.collection.count())
        results = self.collection.query(query_texts=[question], n_results=n)

        tables = results["ids"][0]
        docs = results["documents"][0]
        distances = results["distances"][0]

        schema_context = "\n\n".join(docs)
        ranking = list(zip(tables, distances))
        return schema_context, ranking