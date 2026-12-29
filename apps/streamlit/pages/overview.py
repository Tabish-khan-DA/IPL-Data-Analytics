"""Landing page with high-level dataset coverage."""
import streamlit as st

from apps.streamlit.services.database import query_curated_database
from src.paths import CURATED_DATABASE_PATH


def render() -> None:
    """Render the IPL project overview."""
    st.title("IPL Overview")
    st.caption("A league-wide view of the curated Cricsheet match dataset.")

    try:
        summary = query_curated_database("""
            SELECT
                COUNT(*) AS matches,
                COUNT(DISTINCT EXTRACT(YEAR FROM match_date)) AS seasons,
                MIN(match_date) AS first_match,
                MAX(match_date) AS latest_match
            FROM dim_match
        """)
        teams = query_curated_database("""
            SELECT COUNT(DISTINCT
                CASE
                    WHEN team_name = 'Delhi Daredevils' THEN 'Delhi Capitals'
                    WHEN team_name = 'Kings XI Punjab' THEN 'Punjab Kings'
                    WHEN team_name = 'Royal Challengers Bangalore' THEN 'Royal Challengers Bengaluru'
                    WHEN team_name = 'Rising Pune Supergiants' THEN 'Rising Pune Supergiant'
                    WHEN team_name = 'Pune Warriors' THEN 'Pune Warriors India'
                    ELSE team_name
                END
            ) AS franchises
            FROM dim_team
        """)
    except Exception as exc:
        st.error(f"Unable to load the curated database: {exc}")
        st.info(f"Configured curated database: {CURATED_DATABASE_PATH}")
        return

    row = summary.iloc[0]
    metrics = st.columns(4)
    metrics[0].metric("Matches", f"{int(row['matches']):,}")
    metrics[1].metric("Franchises", f"{int(teams.iloc[0]['franchises']):,}")
    metrics[2].metric("Calendar years", f"{int(row['seasons']):,}")
    metrics[3].metric(
        "Coverage",
        f"{row['first_match']:%Y}–{row['latest_match']:%Y}"
        if row["first_match"] is not None else "—",
    )

    st.divider()
    st.subheader("Explore the tournament")
    st.markdown(
        "- **Teams:** franchise performance, wins, losses and win percentage.\n"
        "- **Players:** batting and bowling performance.\n"
        "- **Team vs Team:** head-to-head records.\n"
        "- **Match Analysis:** match-level results and innings details."
    )
    st.caption(
        "All figures are read from the curated DuckDB. Raw Cricsheet source data is not modified."
    )
