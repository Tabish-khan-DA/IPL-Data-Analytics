"""Tests for canonical IPL franchise identity and curated-name migration."""

import duckdb

from pipelines.transformation.curate import migrate_team_names
from pipelines.transformation.team_identity import canonical_team_name


def test_historical_franchise_aliases_resolve_to_final_names():
    """Keep source aliases mapped to the approved canonical franchise names."""
    assert canonical_team_name("Pune Warriors") == "Pune Warriors India"
    assert canonical_team_name("Rising Pune Supergiants") == "Rising Pune Supergiant"


def test_migrate_team_names_preserves_surrogate_keys_and_is_repeatable(tmp_path):
    """Rename dimension members without changing their stable team keys."""
    database_path = tmp_path / "curated_ipl.duckdb"
    connection = duckdb.connect(str(database_path))
    connection.execute(
        "CREATE TABLE dim_team (team_key BIGINT PRIMARY KEY, team_name VARCHAR UNIQUE)"
    )
    connection.executemany(
        "INSERT INTO dim_team VALUES (?, ?)",
        [(12, "Pune Warriors"), (16, "Rising Pune Supergiants"), (20, "Mumbai Indians")],
    )
    connection.close()

    result = migrate_team_names(database_path)
    assert result == {"teams_checked": 3, "teams_updated": 2}

    connection = duckdb.connect(str(database_path), read_only=True)
    rows = connection.execute(
        "SELECT team_key, team_name FROM dim_team ORDER BY team_key"
    ).fetchall()
    connection.close()

    assert rows == [
        (12, "Pune Warriors India"),
        (16, "Rising Pune Supergiant"),
        (20, "Mumbai Indians"),
    ]
    assert migrate_team_names(database_path) == {
        "teams_checked": 3,
        "teams_updated": 0,
    }
