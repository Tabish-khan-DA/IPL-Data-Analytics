"""DuckDB connection factories for raw and processed project databases."""
from pathlib import Path
import duckdb

from src.paths import RAW_DATABASE_PATH, PROCESSED_DATABASE_PATH


def _connect(path, read_only=False):
    path = Path(path)
    if read_only and not path.exists():
        raise FileNotFoundError(path)
    if not read_only:
        path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path), read_only=read_only)


def get_connection(read_only=False, database_path=RAW_DATABASE_PATH):
    """Connect to raw DuckDB (kept as the default for ingestion compatibility)."""
    if str(database_path) == ":memory:":
        return duckdb.connect(":memory:")
    return _connect(database_path, read_only=read_only)


def get_raw_connection(read_only=False):
    return _connect(RAW_DATABASE_PATH, read_only=read_only)


def get_processed_connection(read_only=False):
    return _connect(PROCESSED_DATABASE_PATH, read_only=read_only)
