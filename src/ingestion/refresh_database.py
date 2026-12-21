"""Download Cricsheet IPL JSON and copy each complete JSON document into DuckDB."""
from src.paths import RAW_DIR
from src.database.connection import get_connection
from src.database.schema import initialize_schema
from src.ingestion.download_data import download_ipl_json_archive
from src.ingestion.detect_updates import inspect_archive


def refresh_database(force_download=False):
    archive = download_ipl_json_archive(RAW_DIR, force=force_download)
    incoming = inspect_archive(archive)
    con = get_connection()
    try:
        initialize_schema(con)
        known = dict(
            con.execute("SELECT match_id, source_sha256 FROM raw_matches").fetchall()
        )

        changed = [
            match_id for match_id, item in incoming.items()
            if known.get(match_id) != item["sha256"]
        ]
        removed = set(known) - set(incoming)

        for match_id in changed:
            item = incoming[match_id]
            con.execute(
                """
                INSERT OR REPLACE INTO raw_matches
                    (match_id, source_file, source_sha256, source_json)
                VALUES (?, ?, ?, ?)
                """,
                [match_id, item["name"], item["sha256"], item["source_json"]],
            )

        for match_id in removed:
            con.execute("DELETE FROM raw_matches WHERE match_id = ?", [match_id])

        return {
            "archive_matches": len(incoming),
            "inserted_or_updated": len(changed),
            "unchanged": len(incoming) - len(changed),
            "removed": len(removed),
            "raw_json_documents": con.execute(
                "SELECT COUNT(*) FROM raw_matches"
            ).fetchone()[0],
        }
    finally:
        con.close()
