# main.py
from src.db_manager import DBManager
from src.schema_retriever import SchemaRetriever
from src.sql_generator import SQLGenerator


def main():
    # Init components (no executor needed)
    db = DBManager()
    retriever = SchemaRetriever()
    generator = SQLGenerator()
    dialect = db.get_dialect()

    print(f" Connected to: {dialect}")
    print("💡 Query generation mode (no execution)\n")

    while True:
        question = input("\n❓ Ask a question (or 'exit'): ").strip()
        if question.lower() in ("exit", "quit"):
            break

        # STEP 1: RETRIEVE relevant tables (RAG)
        schema_context, ranking = retriever.retrieve(question)
        print("\n📋 Retrieved tables:")
        for table, dist in ranking:
            print(f"   • {table:20s} (distance: {dist:.3f})")

        # STEP 2: GENERATE SQL (stop here — no execution)
        sql = generator.generate_sql(question, schema_context, dialect)
        print(f"\n Generated SQL:\n{sql}\n")


if __name__ == "__main__":
    main()