# src/sql_generator.py
import re
from google import genai
from src.config import GEMINI_API_KEY, GEMINI_MODEL


class SQLGenerator:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    def generate_sql(self, question: str, schema_context: str, dialect: str) -> str:
        prompt = f"""You are an expert {dialect} SQL developer.
Convert the user's question into a single valid {dialect} SQL query.

RULES:
- Use ONLY the tables and columns in the schema below.
- Do NOT invent columns or tables.
- Use JOINs based on the FOREIGN KEYS when data spans multiple tables.
- Return ONLY the SQL query. No explanation, no markdown fences.
- If not answerable from the schema, return: SELECT 'INVALID_QUESTION';

DATABASE SCHEMA:
{schema_context}

USER QUESTION: {question}

SQL QUERY:"""
        print(f'-------------------------------------------------')
        print(schema_context)
        response = self.client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        return self._clean(response.text)

    def _clean(self, sql: str) -> str:
        return re.sub(r"```sql|```", "", sql).strip()