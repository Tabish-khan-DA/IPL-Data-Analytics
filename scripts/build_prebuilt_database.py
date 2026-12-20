"""Build the DuckDB file that is distributed through GitHub Releases."""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import DATABASE_PATH
from src.ingestion.refresh_database import refresh_database

OUTPUT_DIR = ROOT / "dist"
OUTPUT_ARCHIVE = OUTPUT_DIR / "ipl.duckdb.zip"


def main() -> None:
    result = refresh_database(force_download=True)
    if not DATABASE_PATH.exists() or DATABASE_PATH.stat().st_size == 0:
        raise RuntimeError("Database build completed without producing a DuckDB file.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        OUTPUT_ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        archive.write(DATABASE_PATH, arcname="ipl.duckdb")

    print(f"Matches in source archive: {result['archive_matches']}")
    print(f"Matches ingested or updated: {result['inserted_or_updated']}")
    print(f"Database size: {DATABASE_PATH.stat().st_size:,} bytes")
    print(f"Release archive: {OUTPUT_ARCHIVE} ({OUTPUT_ARCHIVE.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
