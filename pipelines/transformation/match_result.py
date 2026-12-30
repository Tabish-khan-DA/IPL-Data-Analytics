def create_fact_match_result(con):
    """
    Create the fact_match_result table structure.
    Does not insert any records.
    """

    con.execute("""
        CREATE TABLE IF NOT EXISTS fact_match_result (
            match_key BIGINT PRIMARY KEY,
            match_id BIGINT NOT NULL,
            match_date DATE NOT NULL,
            team_1_key BIGINT NOT NULL,
            team_2_key BIGINT NOT NULL,
            winner_team_key BIGINT,
            decision_method VARCHAR NOT NULL
        );
    """)


def populate_fact_match_result(con, start_year=None):
    """
    Populate fact_match_result using dim_match
    and bridge_match_team.

    Parameters
    ----------
    con : DuckDB connection
        Connection to curated database.

    start_year : int, optional
        If provided, refresh matches from this calendar
        year onwards. If None, refresh all matches.

    Decision methods
    ----------------
    Regular
    Super Over
    Tie
    No Result
    """

    year_filter = ""

    if start_year is not None:
        year_filter = "WHERE YEAR(m.match_date) >= ?"

    query = f"""
        INSERT INTO fact_match_result (
            match_key,
            match_id,
            match_date,
            team_1_key,
            team_2_key,
            winner_team_key,
            decision_method
        )

        SELECT
            m.match_key,
            m.match_id,
            m.match_date,

            MAX(
                CASE
                    WHEN b.team_order = 1
                    THEN b.team_key
                END
            ) AS team_1_key,

            MAX(
                CASE
                    WHEN b.team_order = 2
                    THEN b.team_key
                END
            ) AS team_2_key,

            COALESCE(
                m.eliminator_team_key,
                m.winner_team_key
            ) AS winner_team_key,

            CASE
                WHEN LOWER(COALESCE(m.outcome_result, ''))
                     = 'no result'
                    THEN 'No Result'

                WHEN m.eliminator_team_key IS NOT NULL
                    THEN 'Super Over'

                WHEN LOWER(COALESCE(m.outcome_result, ''))
                     = 'tie'
                    THEN 'Tie'

                ELSE 'Regular'
            END AS decision_method

        FROM dim_match AS m

        INNER JOIN bridge_match_team AS b
            ON m.match_key = b.match_key

        {year_filter}

        GROUP BY
            m.match_key,
            m.match_id,
            m.match_date,
            m.winner_team_key,
            m.eliminator_team_key,
            m.outcome_result
    """

    delete_query = """
        DELETE FROM fact_match_result
    """

    if start_year is not None:
        delete_query += """
            WHERE match_key IN (
                SELECT match_key
                FROM dim_match
                WHERE YEAR(match_date) >= ?
            )
        """

    try:
        con.execute("BEGIN TRANSACTION")

        # Remove existing records in the refresh scope
        if start_year is not None:
            con.execute(delete_query, [start_year])
            con.execute(query, [start_year])
        else:
            con.execute(delete_query)
            con.execute(query)

        con.execute("COMMIT")

    except Exception:
        con.execute("ROLLBACK")
        raise


def add_is_dls_column(con):
    """
    Add the is_dls column to fact_match_result.
    Does not populate any values.
    """

    con.execute("""
        ALTER TABLE fact_match_result
        ADD COLUMN IF NOT EXISTS is_dls BOOLEAN;
    """)


def populate_is_dls(con, start_year=None):
    """
    Populate is_dls using outcome_method from dim_match.

    Parameters
    ----------
    con : DuckDB connection
        Curated database connection.

    start_year : int, optional
        If provided, update matches from this calendar year
        onwards. If None, update all matches.
    """

    query = """
        UPDATE fact_match_result AS f
        SET is_dls = (
            CASE
                WHEN m.outcome_method = 'D/L' THEN TRUE
                ELSE FALSE
            END
        )
        FROM dim_match AS m
        WHERE f.match_key = m.match_key
    """

    if start_year is not None:
        query += " AND YEAR(m.match_date) >= ?"
        con.execute(query, [start_year])
    else:
        con.execute(query)
