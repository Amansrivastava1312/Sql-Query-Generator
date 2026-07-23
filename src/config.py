# src/config.py
import os
from dotenv import load_dotenv

load_dotenv()

DB_URL = os.getenv("DB_URL", "sqlite:///company_erp.db")

CHROMA_DIR = "chroma_store"
COLLECTION_NAME = "company_erp"
EMBED_MODEL = "all-MiniLM-L6-v2"

TOP_K_TABLES = 6                    # ← needed by retriever

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-3.1-flash-lite"
GRAPH_PATH = "storage/schema_graph.pkl"  



