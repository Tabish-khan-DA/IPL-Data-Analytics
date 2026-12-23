"""Copy the curated matches_derived table into the separate processed database."""

import duckdb

from src.paths import PROCESSED_DATABASE_PATH, RAW_DATABASE_PATH


MATCH_COLUMNS = [
    "match_id",
    "team_1",
    "team_2",
    "match_date",
    "season",
    "match_type",
    "venue",
    "city",
    "toss_winner",
    "toss_decision",
    "match_winner",
    "won_by_runs",
    "won_by_wickets",
    "outcome_method",
    "outcome_result",
    "player_of_match",
    "year",
    "month",
    "month_name",
    "day",
    "day_name",
]


def create_processed_database() -> int:
    """Copy matches_derived from raw DuckDB into processed DuckDB as matches."""
    if not RAW_DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Raw database not found: {RAW_DATABASE_PATH}"
        )

    raw_connection = duckdb.connect(
        str(RAW_DATABASE_PATH),
        read_only=True,
    )
    try:
        source_columns = {
            row[0]
            for row in raw_connection.execute(
                "DESCRIBE matches_derived"
            ).fetchall()
        }
        missing_columns = set(MATCH_COLUMNS) - source_columns
        if missing_columns:
            raise ValueError(
                "matches_derived is missing required columns: "
                + ", ".join(sorted(missing_columns))
            )

        matches_df = raw_connection.execute(
            f"SELECT {', '.join(MATCH_COLUMNS)} FROM matches_derived"
        ).df()
    finally:
        raw_connection.close()

    if matches_df.empty:
        raise ValueError("matches_derived contains no records.")

    if matches_df["match_id"].isna().any():
        raise ValueError("matches_derived contains null match_id values.")

    if matches_df["match_id"].duplicated().any():
        raise ValueError("matches_derived contains duplicate match_id values.")

    PROCESSED_DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    processed_connection = duckdb.connect(str(PROCESSED_DATABASE_PATH))
    try:
        existing_table = processed_connection.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'main'
              AND table_name = 'matches'
            """
        ).fetchone()[0]

        if existing_table:
            raise RuntimeError(
                "The processed database already contains a matches table. "
                "It was not overwritten. Inspect that table before deciding "
                "whether to replace it."
            )

        processed_connection.register("matches_source_df", matches_df)
        processed_connection.execute("BEGIN TRANSACTION")
        try:
            processed_connection.execute(
                """
                CREATE TABLE matches AS
                SELECT
                    match_id,
                    team_1,
                    team_2,
                    match_date,
                    season,
                    match_type,
                    venue,
                    city,
                    toss_winner,
                    toss_decision,
                    match_winner,
                    won_by_runs,
                    won_by_wickets,
                    outcome_method,
                    outcome_result,
                    player_of_match,
                    year,
                    month,
                    month_name,
                    day,
                    day_name
                FROM matches_source_df
                """
            )
            processed_connection.execute("COMMIT")
        except Exception:
            processed_connection.execute("ROLLBACK")
            raise
        finally:
            processed_connection.unregister("matches_source_df")

        saved_count = processed_connection.execute(
            "SELECT COUNT(*) FROM matches"
        ).fetchone()[0]

        if saved_count != len(matches_df):
            raise RuntimeError(
                f"Row-count validation failed: source={len(matches_df)}, "
                f"processed={saved_count}."
            )

        return saved_count
    finally:
        processed_connection.close()


if __name__ == "__main__":
    row_count = create_processed_database()
    print(
        f"Created {PROCESSED_DATABASE_PATH} with "
        f"{row_count:,} rows in table matches."
    )
