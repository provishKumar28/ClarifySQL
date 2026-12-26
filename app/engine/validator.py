import sqlglot
from sqlglot import exp

from app.db.schema_reader import read_schema


class SQLValidationError(Exception):
    pass


_FORBIDDEN_NAMES = ["Insert", "Update", "Delete", "Drop", "Create", "Alter",
                    "Command", "Into", "Merge", "Set"]
FORBIDDEN = tuple(getattr(exp, n) for n in _FORBIDDEN_NAMES if hasattr(exp, n))


def validate_sql(sql: str, schema: dict | None = None) -> str:
    """Return the SQL if safe, else raise SQLValidationError."""
    schema = schema or read_schema()
    tables = {t.lower(): {c["name"].lower() for c in info["columns"]}
              for t, info in schema.items()}

    try:
        statements = sqlglot.parse(sql, dialect="mysql")
    except sqlglot.errors.ParseError as e:
        raise SQLValidationError(f"Syntax error: {e}")

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise SQLValidationError("Exactly one SQL statement is allowed.")
    tree = statements[0]

    if not isinstance(tree, (exp.Select, exp.Union)):
        raise SQLValidationError("Only SELECT queries are allowed.")
    for node in tree.walk():
        if isinstance(node, FORBIDDEN):
            raise SQLValidationError(f"Forbidden operation: {type(node).__name__}")

    cte_names = {c.alias.lower() for c in tree.find_all(exp.CTE)}
    alias_to_table = {}
    for t in tree.find_all(exp.Table):
        name = t.name.lower()
        if name in cte_names:
            continue
        if name not in tables:
            raise SQLValidationError(f"Unknown table: {t.name}")
        alias_to_table[(t.alias or t.name).lower()] = name

    select_aliases = {a.alias.lower() for a in tree.find_all(exp.Alias)}
    used_tables = set(alias_to_table.values())

    for col in tree.find_all(exp.Column):
        cname = col.name.lower()
        if col.table:
            tbl = alias_to_table.get(col.table.lower())
            if tbl and cname not in tables[tbl]:
                raise SQLValidationError(f"Unknown column: {col.table}.{col.name}")
        elif cname not in select_aliases:
            if not any(cname in tables[t] for t in used_tables):
                raise SQLValidationError(f"Unknown column: {col.name}")

    return sql