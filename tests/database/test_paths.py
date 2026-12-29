"""Tests for the repository's centralized portable path configuration."""
from pathlib import Path

from src.paths import (
    CURATED_DATABASE_PATH,
    CURATED_DATA_ROOT,
    DATA_ROOT,
    PROJECT_ROOT,
    RAW_DATABASE_PATH,
    RAW_DATA_ROOT,
)


def test_data_paths_are_derived_from_repository_root() -> None:
    """Keep all data locations anchored to the discovered repository root."""
    assert PROJECT_ROOT.is_dir()
    assert DATA_ROOT == PROJECT_ROOT / "data"
    assert RAW_DATA_ROOT == DATA_ROOT / "raw"
    assert CURATED_DATA_ROOT == DATA_ROOT / "curated"
    assert RAW_DATABASE_PATH == RAW_DATA_ROOT / "raw_ipl.duckdb"
    assert CURATED_DATABASE_PATH == CURATED_DATA_ROOT / "curated_ipl.duckdb"


def test_configured_paths_are_absolute_and_portable() -> None:
    """Ensure consumers receive resolved locations, not cwd-relative strings."""
    for path in (
        PROJECT_ROOT,
        DATA_ROOT,
        RAW_DATA_ROOT,
        CURATED_DATA_ROOT,
        RAW_DATABASE_PATH,
        CURATED_DATABASE_PATH,
    ):
        assert isinstance(path, Path)
        assert path.is_absolute()
