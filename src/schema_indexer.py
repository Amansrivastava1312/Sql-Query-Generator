# src/schema_indexer.py
import chromadb
from chromadb.utils import embedding_functions
from src.config import CHROMA_DIR, COLLECTION_NAME, EMBED_MODEL


class SchemaIndexer:
    """Store table schemas as vectors in ChromaDB."""

    def __init__(self):
        self.client = chromadb.PersistentClient(path=CHROMA_DIR)
        self.embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBED_MODEL
        )
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embed_fn,
        )

    def index(self, schemas: dict, force: bool = True):
        # Rebuild fresh to avoid duplicates
        if force and self.collection.count() > 0:
            self.client.delete_collection(COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(
                name=COLLECTION_NAME, embedding_function=self.embed_fn
            )

        ids, docs, metas = [], [], []
        for table, schema_text in schemas.items():
            ids.append(table)
            docs.append(schema_text)
            metas.append({"table": table})
            print(f"Indexed: {table}")

        self.collection.add(ids=ids, documents=docs, metadatas=metas)
        print(f"\n Stored {self.collection.count()} schemas in ChromaDB → '{CHROMA_DIR}'")