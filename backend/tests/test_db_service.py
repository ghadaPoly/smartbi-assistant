import pytest
from db_service import is_safe_query, execute_query


def test_select_is_allowed():
    assert is_safe_query("SELECT * FROM sales")


@pytest.mark.parametrize("sql", [
    "DROP TABLE sales",
    "DELETE FROM sales",
    "SELECT * FROM sales; DROP TABLE sales",
    "UPDATE sales SET quantity = 0",
    "PRAGMA table_info(sales)",
])
def test_dangerous_queries_are_blocked(sql):
    assert not is_safe_query(sql)


def test_execute_query_returns_data():
    df = execute_query("SELECT COUNT(*) AS n FROM sales")
    assert df["n"][0] > 0


def test_execute_query_rejects_unsafe():
    with pytest.raises(ValueError):
        execute_query("DROP TABLE sales")