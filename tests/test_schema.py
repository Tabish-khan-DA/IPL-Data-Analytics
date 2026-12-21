from src.database.connection import get_connection
from src.database.schema import initialize_schema


def test_schema_and_season_migration():
    con = get_connection(database_path=":memory:")
    try:
        initialize_schema(con)
        tables = {row[0] for row in con.execute("SHOW TABLES").fetchall()}
        assert {"matches", "innings", "deliveries", "wickets"} <= tables

        con.execute(
            """
            INSERT INTO matches (match_id, season, match_date)
            VALUES ('test-2008', '2007/08', DATE '2008-04-18'),
                   ('test-2010', '2009/10', DATE '2010-04-12'),
                   ('test-2020', '2020/21', DATE '2020-09-19')
            """
        )
        initialize_schema(con)
        rows = con.execute(
            "SELECT season, source_season FROM matches ORDER BY match_id"
        ).fetchall()
        assert rows == [
            ("2008", "2007/08"),
            ("2010", "2009/10"),
            ("2020", "2020/21"),
        ]
    finally:
        con.close()
