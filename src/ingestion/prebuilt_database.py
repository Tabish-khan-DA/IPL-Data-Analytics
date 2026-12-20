"""Download and install the published, prebuilt IPL DuckDB database."""
from __future__ import annotations

import os
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import duckdb

from src.config import DATABASE_PATH

PREBUILT_DATABASE_URL = (
    "https://github.com/Tabish-khan-DA/IPL-Data-Analytics/"
    "releases/download/prebuilt-db/ipl.duckdb.zip"
)


def install_prebuilt_database(database_path: Path = DATABASE_PATH) -> Path:
    """Download, validate, and atomically install the published database."""
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ipl-db-") as temp_dir:
        temp_dir = Path(temp_dir)
        archive_path = temp_dir / "ipl.duckdb.zip"
        extracted_path = temp_dir / "ipl.duckdb"

        request = urllib.request.Request(
            PREBUILT_DATABASE_URL,
            headers={"User-Agent": "IPL-Data-Analytics/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                with archive_path.open("wb") as output:
                    while chunk := response.read(1024 * 1024):
                        output.write(chunk)
        except Exception as exc:
            raise RuntimeError(
                "The prebuilt IPL database is not available yet. "
                "Please try again later or check the project's GitHub Releases."
            ) from exc

        try:
            with zipfile.ZipFile(archive_path) as archive:
                bad_member = archive.testzip()
                if bad_member:
                    raise RuntimeError(f"Database archive failed validation: {bad_member}")
                candidates = [
                    name for name in archive.namelist()
                    if Path(name).name == "ipl.duckdb" and not name.endswith("/")
                ]
                if len(candidates) != 1:
                    raise RuntimeError("Release archive must contain exactly one ipl.duckdb file.")
                with archive.open(candidates[0]) as source, extracted_path.open("wb") as target:
                    while chunk := source.read(1024 * 1024):
                        target.write(chunk)
        except (zipfile.BadZipFile, OSError) as exc:
            raise RuntimeError("The downloaded database archive is invalid.") from exc

        # Verify the file is a readable DuckDB database with the expected core tables.
        con = duckdb.connect(str(extracted_path), read_only=True)
        try:
            tables = {
                row[0] for row in con.execute(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema='main'"
                ).fetchall()
            }
            required = {"matches", "innings", "deliveries", "wickets", "ingestion_manifest"}
            missing = required - tables
            if missing:
                raise RuntimeError(
                    "The published database is missing required tables: "
                    + ", ".join(sorted(missing))
                )
            match_count = con.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
            if match_count == 0:
                raise RuntimeError("The published database contains no matches.")
        finally:
            con.close()

        staged_path = database_path.with_suffix(".download.tmp")
        try:
            with extracted_path.open("rb") as source, staged_path.open("wb") as target:
                while chunk := source.read(1024 * 1024):
                    target.write(chunk)
            os.replace(staged_path, database_path)
        finally:
            if staged_path.exists():
                staged_path.unlink()

    return database_path
