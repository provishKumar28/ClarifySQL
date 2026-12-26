import pytest

from app.engine.validator import SQLValidationError, validate_sql

SCHEMA = {
    "customers": {"columns": [{"name": "customer_id"}, {"name": "name"}]},
    "orders": {"columns": [{"name": "order_id"}, {"name": "customer_id"},
                           {"name": "total_amount"}, {"name": "status"}]},
}


def ok(sql):
    return validate_sql(sql, SCHEMA)


def test_valid_select():
    ok("SELECT COUNT(*) AS n FROM customers;")


def test_valid_join_with_alias():
    ok("SELECT c.name, SUM(o.total_amount) AS t FROM customers c "
       "JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.name ORDER BY t DESC")


@pytest.mark.parametrize("sql", [
    "DROP TABLE customers",
    "DELETE FROM orders",
    "UPDATE orders SET status='x'",
    "INSERT INTO customers (name) VALUES ('a')",
    "SELECT * FROM customers; DROP TABLE orders",
    "SELECT * FROM customers INTO OUTFILE 'x.txt'",
    "SELECT * FROM ghosts",
    "SELECT fake_col FROM customers",
    "SELECT o.nope FROM orders o",
])
def test_blocked(sql):
    with pytest.raises(SQLValidationError):
        ok(sql)