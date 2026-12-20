from sqlalchemy import inspect

from app.db.connection import engine


def read_schema() -> dict:
    """Return {table: {"columns": [...], "foreign_keys": [...]}}."""
    insp = inspect(engine)
    schema = {}
    for table in insp.get_table_names():
        pk = set(insp.get_pk_constraint(table).get("constrained_columns", []))
        columns = [
            {"name": c["name"], "type": str(c["type"]), "primary_key": c["name"] in pk}
            for c in insp.get_columns(table)
        ]
        fks = [
            {
                "column": fk["constrained_columns"][0],
                "ref_table": fk["referred_table"],
                "ref_column": fk["referred_columns"][0],
            }
            for fk in insp.get_foreign_keys(table)
        ]
        schema[table] = {"columns": columns, "foreign_keys": fks}
    return schema


def schema_to_text(schema: dict | None = None) -> str:
    """Format the schema as compact text for an LLM prompt."""
    schema = schema or read_schema()
    lines = []
    for table, info in schema.items():
        cols = ", ".join(
            f"{c['name']} {c['type']}{' PK' if c['primary_key'] else ''}"
            for c in info["columns"]
        )
        lines.append(f"TABLE {table} ({cols})")
        for fk in info["foreign_keys"]:
            lines.append(f"  FK {table}.{fk['column']} -> {fk['ref_table']}.{fk['ref_column']}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(schema_to_text())