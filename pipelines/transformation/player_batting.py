"""DDL for the player-season batting performance fact table.

This module creates the table structure only. Population logic is intentionally
kept separate and will be added after the schema is reviewed.
"""

from __future__ import annotations

import duckdb


CREATE_PLAYER_SEASON_BATTING_TABLE = """
CREATE TABLE IF NOT EXISTS fact_player_season_batting_performance (
    person_key BIGINT NOT NULL,
    player_name VARCHAR NOT NULL,
    team_key BIGINT NOT NULL,
    team_name VARCHAR NOT NULL,
    season VARCHAR NOT NULL,

    matches_played BIGINT NOT NULL,
    matches_batted BIGINT NOT NULL,

    runs BIGINT NOT NULL,
    balls_faced BIGINT NOT NULL,

    batting_average DOUBLE,
    strike_rate DOUBLE,

    highest_score BIGINT NOT NULL,
    highest_score_not_out BOOLEAN NOT NULL,

    not_outs BIGINT NOT NULL,
    dismissals BIGINT NOT NULL,

    fifties BIGINT NOT NULL,
    hundreds BIGINT NOT NULL,
    fours BIGINT NOT NULL,
    sixes BIGINT NOT NULL,
    ducks BIGINT NOT NULL,

    PRIMARY KEY (person_key, team_key, season),

    CHECK (matches_played >= 0),
    CHECK (matches_batted >= 0),
    CHECK (matches_batted <= matches_played),
    CHECK (runs >= 0),
    CHECK (balls_faced >= 0),
    CHECK (highest_score >= 0),
    CHECK (not_outs >= 0),
    CHECK (dismissals >= 0),
    CHECK (fifties >= 0),
    CHECK (hundreds >= 0),
    CHECK (fours >= 0),
    CHECK (sixes >= 0),
    CHECK (ducks >= 0)
);
"""


def create_fact_player_season_batting_performance(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """Create the empty player-season batting performance table.

    The function executes DDL only; it does not insert, update, or delete data.
    """
    connection.execute(CREATE_PLAYER_SEASON_BATTING_TABLE)
