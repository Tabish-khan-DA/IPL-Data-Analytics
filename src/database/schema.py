"""Minimal DuckDB schema for a faithful Cricsheet JSON mirror."""
from src.database.connection import get_connection

DDL = """
CREATE TABLE IF NOT EXISTS raw_matches(
    match_id VARCHAR PRIMARY KEY,
    source_file VARCHAR NOT NULL,
    source_sha256 VARCHAR NOT NULL,
    source_json VARCHAR NOT NULL
);
"""


def initialize_schema(connection=None):
    own = connection is None
    con = connection or get_connection()
    try:
        con.execute(DDL)
    finally:
        if own:
            con.close()
