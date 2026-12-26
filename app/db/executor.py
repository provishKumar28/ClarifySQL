from datetime import date, datetime
from decimal import Decimal

from app.db.connection import engine


def _clean(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return v


def run_query(sql: str, max_rows: int = 100) -> tuple[list[str], list[list]]:
    with engine.connect() as conn:
        conn.exec_driver_sql("SET SESSION MAX_EXECUTION_TIME=5000")  # 5 sec
        result = conn.exec_driver_sql(sql.replace("%", "%%"))
        columns = list(result.keys())
        rows = result.fetchmany(max_rows)
    return columns, [[_clean(v) for v in r] for r in rows]