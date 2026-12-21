"""Apply safe, repeatable schema/data migrations to the local IPL DuckDB database."""
from src.config import DATABASE_PATH
from src.database.connection import get_connection
from src.database.schema import initialize_schema


def main():
    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"IPL DuckDB database not found at {DATABASE_PATH}. "
            "Run the project data setup first."
        )

    con = get_connection()
    try:
        initialize_schema(con)
        season_counts = con.execute(
            """
            SELECT season, COUNT(*) AS match_count
            FROM matches
            GROUP BY season
            ORDER BY TRY_CAST(season AS INTEGER)
            """
        ).df()
        print(f"Updated database: {DATABASE_PATH}")
        print("Season values now stored in DuckDB:")
        print(season_counts.to_string(index=False))
    finally:
        con.close()


if __name__ == "__main__":
    main()
