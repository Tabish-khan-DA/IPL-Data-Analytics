"""Download Cricsheet data and load lossless raw JSON records into DuckDB."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from connectors.cricsheet.downloader import DEFAULT_DATA_ROOT, download_ipl_archive

RAW_DATABASE_NAME = "raw_ipl.duckdb"
RAW_MATCHES_TABLE = "raw_matches"


def _sha256_file(path: Path) -> str:
    """Return a stable SHA-256 checksum for a source JSON file."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_raw_matches(data_root: Path | str = DEFAULT_DATA_ROOT) -> dict[str, Any]:
    """Create or update raw_ipl.duckdb while preserving each complete JSON document.

    Each Cricsheet match remains one row in raw_matches. The raw_json column
    stores the complete JSON document; no innings, deliveries, or fields are
    flattened, filtered, or cleaned. Source JSON files remain untouched on disk.
    Unchanged files are skipped on later runs and changed/new files are upserted.
    """
    root = Path(data_root)
    source_directory = root / "ipl_json"
    database_path = root / RAW_DATABASE_NAME
    if not source_directory.is_dir():
        raise FileNotFoundError(
            f"Cricsheet source directory not found: {source_directory}. "
            "Run the downloader before loading raw matches."
        )

    json_files = sorted(source_directory.rglob("*.json"))
    if not json_files:
        raise FileNotFoundError(f"No Cricsheet JSON files found under {source_directory}.")

    root.mkdir(parents=True, exist_ok=True)
    inserted = 0
    updated = 0
    unchanged = 0
    connection = duckdb.connect(str(database_path))
    try:
        # Keep the original match document in a single JSON column for lossless access.
        connection.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {RAW_MATCHES_TABLE} (
                source_file VARCHAR PRIMARY KEY,
                match_id VARCHAR NOT NULL,
                raw_json JSON NOT NULL,
                source_sha256 VARCHAR NOT NULL,
                loaded_at_utc TIMESTAMP WITH TIME ZONE NOT NULL
            )
            """
        )

        for source_path in json_files:
            relative_name = source_path.relative_to(source_directory).as_posix()
            source_hash = _sha256_file(source_path)
            existing = connection.execute(
                f"SELECT source_sha256 FROM {RAW_MATCHES_TABLE} WHERE source_file = ?",
                [relative_name],
            ).fetchone()
            if existing and existing[0] == source_hash:
                unchanged += 1
                continue

            # Parse to validate the document and derive only its source filename ID.
            # The original text is passed directly to DuckDB's JSON type.
            raw_text = source_path.read_text(encoding="utf-8")
            parsed = json.loads(raw_text)
            if not isinstance(parsed, dict):
                raise ValueError(f"Expected a JSON object in {source_path}")
            match_id = source_path.stem
            loaded_at = datetime.now(timezone.utc)
            connection.execute(
                f"""
                INSERT INTO {RAW_MATCHES_TABLE}
                    (source_file, match_id, raw_json, source_sha256, loaded_at_utc)
                VALUES (?, ?, ?::JSON, ?, ?)
                ON CONFLICT (source_file) DO UPDATE SET
                    match_id = excluded.match_id,
                    raw_json = excluded.raw_json,
                    source_sha256 = excluded.source_sha256,
                    loaded_at_utc = excluded.loaded_at_utc
                """,
                [relative_name, match_id, raw_text, source_hash, loaded_at],
            )
            if existing:
                updated += 1
            else:
                inserted += 1

        total_rows = connection.execute(
            f"SELECT COUNT(*) FROM {RAW_MATCHES_TABLE}"
        ).fetchone()[0]
    finally:
        connection.close()

    return {
        "database": str(database_path),
        "table": RAW_MATCHES_TABLE,
        "source_json_files": len(json_files),
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "total_rows": total_rows,
    }


def main() -> None:
    """Download Cricsheet source files and populate only the raw DuckDB database."""
    parser = argparse.ArgumentParser(
        description="Download Cricsheet IPL JSON and populate data/raw/raw_ipl.duckdb."
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=DEFAULT_DATA_ROOT,
        help="Raw data directory (default: data/raw).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Download and validate a fresh Cricsheet archive before loading.",
    )
    args = parser.parse_args()

    download_result = download_ipl_archive(data_root=args.data_root, force=args.force)
    database_result = load_raw_matches(data_root=args.data_root)
    print(
        json.dumps(
            {"download": download_result, "database": database_result},
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
