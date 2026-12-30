
def standardize_match_season(con, start_year=None):
    """
    Standardize match seasons using the calendar year
    extracted from match_date.

    If start_year is provided, only matches from that
    year onwards are updated.

    If start_year is None, all eligible matches are updated.
    """

    query = """
        UPDATE dim_match
        SET season = CAST(YEAR(match_date) AS VARCHAR)
        WHERE match_date IS NOT NULL
          AND season IS DISTINCT FROM CAST(YEAR(match_date) AS VARCHAR)
    """

    if start_year is not None:
        query += " AND YEAR(match_date) >= ?"
        con.execute(query, [start_year])
    else:
        con.execute(query)
        
        
        
        
def standardize_event_stage(con, start_year=None):
    """
    Replace missing event_stage values with 'Round'.

    If start_year is provided, only update matches from
    that calendar year onwards.

    If start_year is None, update all eligible matches.
    """

    query = """
        UPDATE dim_match
        SET event_stage = 'Round'
        WHERE event_stage IS NULL
    """

    if start_year is not None:
        query += " AND YEAR(match_date) >= ?"
        con.execute(query, [start_year])
    else:
        con.execute(query)