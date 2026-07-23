# main_agent.py
import re
import json

from google import genai

from src.db_manager import DBManager
from src.schema_retriever import SchemaRetriever
from src.sql_generator import SQLGenerator
from src.config import GEMINI_API_KEY, GEMINI_MODEL, DEFAULT_EMAIL
from src import tools


# ==========================================================
# INTENT ROUTER — one message → {question, export, email, email_to}
# ==========================================================
def parse_intent(client, user_message: str) -> dict:
    """Use Gemini to split the message into the core question + requested actions."""
    prompt = f"""You are an intent router for a text-to-SQL agent.
Read the user's message and return ONLY valid JSON (no markdown, no explanation).

Keys:
- "question": the core DATA question only, with any export/email words removed.
- "export": "pdf", "txt", or null
- "email": true or false
- "email_to": a recipient email address if the user gave one, else null

Examples:
"top 5 customers by payment, export as pdf and mail me"
 -> {{"question": "top 5 customers by payment", "export": "pdf", "email": true, "email_to": null}}
"list all products as text"
 -> {{"question": "list all products", "export": "txt", "email": false, "email_to": null}}
"total sales per country, email it to raj@x.com"
 -> {{"question": "total sales per country", "export": null, "email": true, "email_to": "raj@x.com"}}
"how many orders are there"
 -> {{"question": "how many orders are there", "export": null, "email": false, "email_to": null}}

USER MESSAGE: "{user_message}"

JSON:"""
    resp = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    raw = re.sub(r"```json|```", "", resp.text).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # safe fallback: treat whole message as the question, no extra actions
        return {"question": user_message, "export": None,
                "email": False, "email_to": None}


def main():
    # ---------- STEP 0: INIT COMPONENTS ----------
    db = DBManager()
    retriever = SchemaRetriever()
    generator = SQLGenerator()
    dialect = db.get_dialect()
    router = genai.Client(api_key=GEMINI_API_KEY)     # for intent parsing

    print("🤖 Agentic Text-to-SQL ready.")
    print(f" Connected to: {dialect}")
    print("💡 Just ask naturally, e.g.:")
    print("   'top 5 customers by payment, export as pdf and mail me'\n")

    # ---------- MAIN LOOP ----------
    while True:
        user_message = input("\n❓ Ask (or 'exit'): ").strip()
        if user_message.lower() in ("exit", "quit"):
            print("👋 Bye, Aman!")
            break
        if not user_message:
            continue

        # ===== STEP 1: PARSE INTENT (question + actions in one go) =====
        plan = parse_intent(router, user_message)

        # 👇 SAVE the LLM intent response to its own JSON for further processing
        tools.save_intent(user_message, plan)

        question = plan.get("question") or user_message
        print(f"\n🧭 Understood → question: '{question}' | "
              f"export: {plan.get('export')} | email: {plan.get('email')}")

        # ===== STEP 2: RETRIEVE + GENERATE SQL =====
        schema_context, ranking = retriever.retrieve(question)
        print("\n📋 Retrieved tables:")
        for table, dist in ranking:
            print(f"   • {table:20s} (distance: {dist:.3f})")

        sql = generator.generate_sql(question, schema_context, dialect)
        print(f"\n Generated SQL:\n{sql}\n")

        # ===== STEP 3: ACT ON THE PARSED INTENT =====
        file_path = None

        # export if asked
        if plan.get("export") == "pdf":
            file_path = tools.export_pdf(question, sql, schema_context)
        elif plan.get("export") == "txt":
            file_path = tools.export_txt(question, sql, schema_context)

        # email ONLY if asked
        if plan.get("email"):
            to_addr = plan.get("email_to")
            # ask for address only if the user didn't already give one
            if not to_addr:
                entered = input("   ✉️  Send to (press Enter for default): ").strip()
                to_addr = entered if entered else DEFAULT_EMAIL

            tools.send_email(
                to_address=to_addr,
                subject="Your Text-to-SQL Result",
                body=f"Question:\n{question}\n\nGenerated SQL:\n{sql}",
                attachment=file_path,      # attaches PDF/TXT if one was created
            )


if __name__ == "__main__":
    main()