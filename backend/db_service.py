import re
import sqlite3
from pathlib import Path
import pandas as pd

_CANDIDATES = [
    Path(__file__).resolve().parent / "data" / "sample_sales.db",         # dans Docker
    Path(__file__).resolve().parent.parent / "data" / "sample_sales.db",  # en local
]
DB_PATH = next((p for p in _CANDIDATES if p.exists()), _CANDIDATES[0])

FORBIDDEN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE,
)


def is_safe_query(sql: str) -> bool:
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned.upper().startswith("SELECT"):
        return False
    if ";" in cleaned:  # une seule instruction autorisée
        return False
    return not FORBIDDEN.search(cleaned)


def execute_query(sql: str) -> pd.DataFrame:
    if not is_safe_query(sql):
        raise ValueError("Requête non autorisée détectée")
    # Ouverture en lecture seule : deuxième ligne de défense
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()