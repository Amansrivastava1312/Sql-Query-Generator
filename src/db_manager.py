# src/db_manager.py
from sqlalchemy import create_engine, inspect, text
import pandas as pd
from src.config import DB_URL


class DBManager:
    """Connect to any SQL DB and extract its schema."""

    def __init__(self, db_url: str = DB_URL):
        self.engine = create_engine(db_url)
        self.inspector = inspect(self.engine)

    def get_table_names(self):
        return self.inspector.get_table_names()

    def build_schema_text(self, table_name: str) -> str:
        columns = self.inspector.get_columns(table_name)
        pk = self.inspector.get_pk_constraint(table_name).get("constrained_columns", [])
        fks = self.inspector.get_foreign_keys(table_name)

        lines = [f"TABLE: {table_name}", "COLUMNS:"]
        for col in columns:
            tag = " [PRIMARY KEY]" if col["name"] in pk else ""
            lines.append(f"  - {col['name']} ({col['type']}){tag}")

        if fks:
            lines.append("FOREIGN KEYS:")
            for fk in fks:
                local = ", ".join(fk["constrained_columns"])
                ref = fk["referred_table"]
                ref_cols = ", ".join(fk["referred_columns"])
                lines.append(f"  - {local} -> {ref}({ref_cols})")

        return "\n".join(lines)

    def get_all_schemas(self) -> dict:
        """Return {table_name: schema_text} for all tables."""
        return {t: self.build_schema_text(t) for t in self.get_table_names()}

    # ---------- ADDED ----------
    def get_dialect(self) -> str:
        """Returns DB type: 'sqlite', 'mysql', 'postgresql', etc."""
        return self.engine.dialect.name

    def run_query(self, sql: str) -> pd.DataFrame:
        """Run a SQL query and return results as a DataFrame (for later use)."""
        with self.engine.connect() as conn:
            result = conn.execute(text(sql))
            rows = result.fetchall()
            cols = result.keys()
        return pd.DataFrame(rows, columns=cols)
        # ---------- ADDED: structured schema for GRAPH indexer ----------
    def get_structured_schemas(self) -> dict:
        """
        Return structured schema for each table (works for ANY dialect):
        {
          "orders": {
            "schema_text": "...",
            "primary_key": "order_id",
            "columns": ["order_id", "customer_id", "amount"],
            "foreign_keys": [
                {"column": "customer_id", "ref_table": "customers", "ref_column": "id"}
            ]
          }
        }
        """
        schemas = {}

        for table in self.get_table_names():
            columns_info = self.inspector.get_columns(table)
            pk_cols = self.inspector.get_pk_constraint(table).get("constrained_columns", [])
            fks_info = self.inspector.get_foreign_keys(table)

            columns = [c["name"] for c in columns_info]
            primary_key = pk_cols[0] if pk_cols else None

            foreign_keys = []
            for fk in fks_info:
                # pair each local column with its referred column
                for local_col, ref_col in zip(fk["constrained_columns"], fk["referred_columns"]):
                    foreign_keys.append({
                        "column": local_col,
                        "ref_table": fk["referred_table"],
                        "ref_column": ref_col,
                    })

            schemas[table] = {
                "schema_text": self.build_schema_text(table),   # 👈 reuse your existing method!
                "primary_key": primary_key,
                "columns": columns,
                "foreign_keys": foreign_keys,
            }

        return schemas