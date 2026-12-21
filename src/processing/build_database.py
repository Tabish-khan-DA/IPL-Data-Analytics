"""Incrementally transform raw Cricsheet tables into the curated DuckDB database."""
from pathlib import Path
import duckdb
from src.paths import RAW_DATABASE_PATH, PROCESSED_DATABASE_PATH
from src.processing.cleaning import standardize_match_seasons

PROCESSING_VERSION = "2"


def _quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'


def _sql_string(value):
    return "'" + str(value).replace("'", "''") + "'"


def build_processed_database(raw_path=RAW_DATABASE_PATH, processed_path=PROCESSED_DATABASE_PATH, force_rebuild=False):
    raw_path = Path(raw_path).resolve()
    processed_path = Path(processed_path).resolve()
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw DuckDB database not found: {raw_path}")
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(processed_path))
    try:
        con.execute(f"ATTACH {_sql_string(raw_path)} AS raw (READ_ONLY)")
        con.execute("CREATE TABLE IF NOT EXISTS processing_metadata (key VARCHAR PRIMARY KEY, value VARCHAR)")
        previous = con.execute("SELECT value FROM processing_metadata WHERE key='processing_version'").fetchone()
        rebuild = force_rebuild or previous is None or previous[0] != PROCESSING_VERSION
        table_names = [r[0] for r in con.execute("""
            SELECT table_name FROM duckdb_tables()
            WHERE database_name='raw' AND schema_name='main' ORDER BY table_name
        """).fetchall()]
        if "ingestion_manifest" not in table_names:
            raise RuntimeError("Raw database has no ingestion_manifest; run raw ingestion first.")

        # Detect source schema drift. A changed raw schema forces a clean processed rebuild.
        if not rebuild:
            for table in table_names:
                raw_columns = [r[0] for r in con.execute(
                    "SELECT column_name FROM duckdb_columns() "
                    f"WHERE database_name='raw' AND schema_name='main' "
                    f"AND table_name={_sql_string(table)} ORDER BY column_index"
                ).fetchall()]
                processed_exists = con.execute(
                    "SELECT COUNT(*) FROM information_schema.tables "
                    "WHERE table_catalog=current_database() AND table_schema='main' AND table_name=?", [table]
                ).fetchone()[0]
                if not processed_exists:
                    rebuild = True
                    break
                processed_columns = [r[0] for r in con.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_catalog=current_database() AND table_schema='main' AND table_name=? ORDER BY ordinal_position",
                    [table],
                ).fetchall()]
                expected_columns = raw_columns + (["source_season"] if table == "matches" and "source_season" not in raw_columns else [])
                if processed_columns != expected_columns:
                    rebuild = True
                    break

        if rebuild:
            for name, kind in con.execute("""
                SELECT table_name, table_type FROM information_schema.tables
                WHERE table_catalog=current_database() AND table_schema='main' AND table_name <> 'processing_metadata'
                ORDER BY CASE WHEN table_type='VIEW' THEN 0 ELSE 1 END
            """).fetchall():
                con.execute(f"DROP {'VIEW' if kind == 'VIEW' else 'TABLE'} IF EXISTS {_quote_identifier(name)}")

        raw_hashes = dict(con.execute("SELECT match_id, source_sha256 FROM raw.ingestion_manifest").fetchall())
        raw_ids = set(raw_hashes)
        manifest_exists = con.execute("""
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_catalog=current_database() AND table_schema='main' AND table_name='ingestion_manifest'
        """).fetchone()[0] > 0
        if rebuild or not manifest_exists:
            changed_ids, removed_ids = raw_ids, set()
        else:
            processed_hashes = dict(con.execute("SELECT match_id, source_sha256 FROM ingestion_manifest").fetchall())
            changed_ids = {mid for mid, digest in raw_hashes.items() if processed_hashes.get(mid) != digest}
            removed_ids = set(processed_hashes) - raw_ids

        if changed_ids or removed_ids or rebuild:
            con.execute("BEGIN TRANSACTION")
            try:
                for table in table_names:
                    qtable = _quote_identifier(table)
                    raw_columns = [r[0] for r in con.execute(
                        "SELECT column_name FROM duckdb_columns() "
                        f"WHERE database_name='raw' AND schema_name='main' AND table_name={_sql_string(table)} ORDER BY column_index"
                    ).fetchall()]
                    if "match_id" not in raw_columns:
                        continue
                    columns_sql = ", ".join(_quote_identifier(c) for c in raw_columns)
                    exists = con.execute(
                        "SELECT COUNT(*) FROM information_schema.tables WHERE table_catalog=current_database() AND table_schema='main' AND table_name=?",
                        [table],
                    ).fetchone()[0]
                    if not exists:
                        con.execute(f"CREATE TABLE {qtable} AS SELECT {columns_sql} FROM raw.{qtable} WHERE FALSE")
                    all_ids = sorted(changed_ids | removed_ids)
                    if all_ids:
                        placeholders = ", ".join("?" for _ in all_ids)
                        con.execute(f"DELETE FROM {qtable} WHERE match_id IN ({placeholders})", all_ids)
                    if changed_ids:
                        ids = sorted(changed_ids)
                        placeholders = ", ".join("?" for _ in ids)
                        con.execute(
                            f"INSERT INTO {qtable} ({columns_sql}) SELECT {columns_sql} "
                            f"FROM raw.{qtable} WHERE match_id IN ({placeholders})", ids
                        )

                # Drop the dependent view before replacing the curated matches table.
                con.execute("DROP VIEW IF EXISTS v_delivery_summary")
                matches_df = con.execute("SELECT * FROM matches").df()
                cleaned_matches = standardize_match_seasons(matches_df)
                con.register("_cleaned_matches_df", cleaned_matches)
                con.execute("CREATE OR REPLACE TABLE matches AS SELECT * FROM _cleaned_matches_df")
                con.unregister("_cleaned_matches_df")

                con.execute("DROP VIEW IF EXISTS v_delivery_summary")
                con.execute("""
                    CREATE VIEW v_delivery_summary AS
                    SELECT d.*, i.batting_team, m.season, m.match_date, m.venue, m.city
                    FROM deliveries d JOIN innings i USING(match_id, innings_number)
                    JOIN matches m USING(match_id)
                """)
                con.execute("INSERT OR REPLACE INTO processing_metadata VALUES ('processing_version', ?)", [PROCESSING_VERSION])
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise

        season_counts = con.execute(
            "SELECT season, COUNT(*) AS match_count FROM matches "
            "GROUP BY season ORDER BY TRY_CAST(season AS INTEGER)"
        ).df()
        return {
            "raw_matches": len(raw_ids), "processed_matches": len(raw_ids),
            "matches_changed": len(changed_ids), "matches_removed": len(removed_ids),
            "season_counts": season_counts, "processed_path": processed_path,
        }
    finally:
        con.close()
