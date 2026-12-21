"""Canonical, machine-independent paths for the IPL project."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw" / "cricsheet"
DATABASE_DIR = DATA_DIR / "database"
RAW_DATABASE_PATH = DATABASE_DIR / "ipl_raw.duckdb"
PROCESSED_DIR = DATA_DIR / "processed"
PROCESSED_DATABASE_PATH = PROCESSED_DIR / "ipl_processed.duckdb"
# Backwards-compatible alias: ingestion and raw inspection use DATABASE_PATH.
DATABASE_PATH = RAW_DATABASE_PATH
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
REPORTS_DIR = PROJECT_ROOT / "reports"
TESTS_DIR = PROJECT_ROOT / "tests"
CRICSHEET_URL = "https://cricsheet.org/downloads/ipl_json.zip"
