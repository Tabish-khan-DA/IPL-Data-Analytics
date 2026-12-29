"""Central, portable filesystem paths for the IPL analytics project.

All repository data locations are derived from this module's location. Application,
ingestion, and analysis code should import these constants instead of rebuilding
repository-relative paths independently.
"""
from pathlib import Path

# src/ is directly below the repository root; this remains portable across machines.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_ROOT = PROJECT_ROOT / "data"
RAW_DATA_ROOT = DATA_ROOT / "raw"
CURATED_DATA_ROOT = DATA_ROOT / "curated"

RAW_DATABASE_PATH = RAW_DATA_ROOT / "raw_ipl.duckdb"
CURATED_DATABASE_PATH = CURATED_DATA_ROOT / "curated_ipl.duckdb"
