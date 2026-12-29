"""Read-only access to the curated IPL DuckDB database."""
from pathlib import Path

import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CURATED_DB_PATH = PROJECT_ROOT / "data" / "curated" / "curated_ipl.duckdb"


def query_curated_database(sql: str, parameters: list | None = None) -> pd.DataFrame:
    """Execute a read-only query against the curated database.

    Raises:
        FileNotFoundError: When the curated database has not been created.
        duckdb.Error: When the query or database operation fails.
    """
    if not CURATED_DB_PATH.is_file():
        raise FileNotFoundError(
            "The curated IPL database was not found at "
            f"{CURATED_DB_PATH}. Build data/curated/curated_ipl.duckdb first."
        )

    connection = duckdb.connect(str(CURATED_DB_PATH), read_only=True)
    try:
        if parameters is None:
            return connection.execute(sql).df()
        return connection.execute(sql, parameters).df()
    finally:
        connection.close()


def get_available_years() -> list[int]:
    """Return calendar years represented in curated matches."""
    query = """
        SELECT DISTINCT EXTRACT(YEAR FROM match_date)::INTEGER AS year
        FROM dim_match
        WHERE match_date IS NOT NULL
        ORDER BY year
    """
    result = query_curated_database(query)
    return result["year"].astype(int).tolist()
