"""Incrementally transform raw Cricsheet tables into the curated DuckDB database.

Cleaning rules live here and are called by the cleaning notebook and refresh command.
The raw database is attached read-only and is never modified.
"""
from pathlib import Path
import duckdb

from src.paths import RAW_DATABASE_PATH, PROCESSED_DATABASE_PATH

PROCESSING_VERSION = "1"


def _quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'


def _sql_string(value):
    return "'" + str(value).replace("'", "''") + "'"


def build_processed_database(
    raw_path=RAW_DATABASE_PATH,
    processed_path=PROCESSED_DATABASE_PATH,
    force_rebuild=False,
):
    raw_path = Path(raw_path).resolve()
    processed_path = Path(processed_path).resolve()
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw DuckDB database not found: {raw_path}")
    processed_path.parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(processed_path))
    try:
        con.execute(f"ATTACH {_sql_string(raw_path)} AS raw (READ_ONLY)")
        con.execute("""
            CREATE TABLE IF NOT EXISTS processing_metadata (
                key VARCHAR PRIMARY KEY,
                value VARCHAR
            )
        """)
        previous = con.execute(
            "SELECT value FROM processing_metadata WHERE key='processing_version'"
        ).fetchone()
        rebuild = force_rebuild or previous is None or previous[0] != PROCESSING_VERSION

        raw_tables = con.execute("""
            SELECT table_name
            FROM raw.information_schema.tables
            WHERE table_schema='main' AND table_type='BASE TABLE'
            ORDER BY table_name
        """).fetchall()
        table_names = [row[0] for row in raw_tables]

        if rebuild:
            existing = con.execute("""
                SELECT table_name, table_type
                FROM information_schema.tables
                WHERE table_schema='main' AND table_name <> 'processing_metadata'
            """).fetchall()
            for name, kind in existing:
                con.execute(
                    f"DROP {'VIEW' if kind == 'VIEW' else 'TABLE'} IF EXISTS {_quote_identifier(name)}"
                )

        if "ingestion_manifest" not in table_names:
            raise RuntimeError("Raw database has no ingestion_manifest; run raw ingestion first.")

        raw_ids = {
            row[0] for row in con.execute(
                "SELECT match_id FROM raw.ingestion_manifest"
            ).fetchall()
        }
        if rebuild:
            changed_ids = raw_ids
        else:
            processed_hashes = dict(
                con.execute("SELECT match_id, source_sha256 FROM ingestion_manifest").fetchall()
            ) if con.execute("""
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema='main' AND table_name='ingestion_manifest'
            """).fetchone()[0] else {}
            raw_hashes = dict(
                con.execute("SELECT match_id, source_sha256 FROM raw.ingestion_manifest").fetchall()
            )
            changed_ids = {
                match_id for match_id, digest in raw_hashes.items()
                if processed_hashes.get(match_id) != digest
            }

        removed_ids = set()
        if not rebuild and con.execute("""
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_schema='main' AND table_name='ingestion_manifest'
        """).fetchone()[0]:
            processed_ids = {
                row[0] for row in con.execute("SELECT match_id FROM ingestion_manifest").fetchall()
            }
            removed_ids = processed_ids - raw_ids

        if changed_ids or removed_ids or rebuild:
            con.execute("BEGIN TRANSACTION")
            try:
                for table in table_names:
                    qtable = _quote_identifier(table)
                    raw_columns = [
                        row[0] for row in con.execute(
                            f"SELECT column_name FROM raw.information_schema.columns "
                            f"WHERE table_schema='main' AND table_name={_sql_string(table)} "
                            "ORDER BY ordinal_position"
                        ).fetchall()
                    ]
                    if "match_id" not in raw_columns:
                        continue
                    columns_sql = ", ".join(_quote_identifier(col) for col in raw_columns)
                    exists = con.execute(
                        "SELECT COUNT(*) FROM information_schema.tables "
                        "WHERE table_schema='main' AND table_name=?",
                        [table],
                    ).fetchone()[0]
                    if not exists:
                        con.execute(
                            f"CREATE TABLE {qtable} AS SELECT {columns_sql} "
                            f"FROM raw.{qtable} WHERE FALSE"
                        )
                    if changed_ids or removed_ids:
                        all_ids = sorted(changed_ids | removed_ids)
                        placeholders = ", ".join("?" for _ in all_ids)
                        con.execute(
                            f"DELETE FROM {qtable} WHERE match_id IN ({placeholders})",
                            all_ids,
                        )
                    if changed_ids:
                        ids = sorted(changed_ids)
                        placeholders = ", ".join("?" for _ in ids)
                        con.execute(
                            f"INSERT INTO {qtable} ({columns_sql}) "
                            f"SELECT {columns_sql} FROM raw.{qtable} "
                            f"WHERE match_id IN ({placeholders})",
                            ids,
                        )

                # Preserve the source label, while canonicalising only the processed copy.
                con.execute(
                    "ALTER TABLE matches ADD COLUMN IF NOT EXISTS source_season VARCHAR"
                )
                if changed_ids:
                    ids = sorted(changed_ids)
                    placeholders = ", ".join("?" for _ in ids)
                    con.execute(
                        f"UPDATE matches SET source_season = season, "
                        f"season = CASE WHEN match_date IS NOT NULL "
                        f"THEN CAST(EXTRACT(YEAR FROM match_date) AS VARCHAR) "
                        f"ELSE season END WHERE match_id IN ({placeholders})",
                        ids,
                    )
                con.execute("DROP VIEW IF EXISTS v_delivery_summary")
                con.execute("""
                    CREATE VIEW v_delivery_summary AS
                    SELECT d.*, i.batting_team, m.season, m.match_date, m.venue, m.city
                    FROM deliveries d
                    JOIN innings i USING(match_id, innings_number)
                    JOIN matches m USING(match_id)
                """)
                con.execute(
                    "INSERT OR REPLACE INTO processing_metadata VALUES ('processing_version', ?)",
                    [PROCESSING_VERSION],
                )
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise

        counts = con.execute(
            "SELECT season, COUNT(*) AS match_count FROM matches "
            "GROUP BY season ORDER BY TRY_CAST(season AS INTEGER)"
        ).df()
        return {
            "raw_matches": len(raw_ids),
            "processed_matches": len(raw_ids),
            "matches_changed": len(changed_ids),
            "matches_removed": len(removed_ids),
            "season_counts": counts,
            "processed_path": processed_path,
        }
    finally:
        con.close()
