"""Franchise-level performance analysis."""
import streamlit as st

from apps.streamlit.services.database import get_available_years, query_curated_database


TEAM_PERFORMANCE_SQL = """
WITH team_lookup AS (
    SELECT
        team_key,
        CASE
            WHEN team_name = 'Delhi Daredevils' THEN 'Delhi Capitals'
            WHEN team_name = 'Kings XI Punjab' THEN 'Punjab Kings'
            WHEN team_name = 'Royal Challengers Bangalore' THEN 'Royal Challengers Bengaluru'
            WHEN team_name = 'Rising Pune Supergiants' THEN 'Rising Pune Supergiant'
            WHEN team_name = 'Pune Warriors' THEN 'Pune Warriors India'
            ELSE team_name
        END AS team
    FROM dim_team
),
participations AS (
    SELECT DISTINCT
        b.match_key,
        t.team,
        m.match_date,
        m.winner_team_key,
        m.outcome_result,
        winner.team AS winner
    FROM bridge_match_team b
    JOIN team_lookup t ON t.team_key = b.team_key
    JOIN dim_match m ON m.match_key = b.match_key
    LEFT JOIN team_lookup winner ON winner.team_key = m.winner_team_key
)
SELECT
    team AS "Team",
    COUNT(DISTINCT match_key) AS "Matches played",
    COUNT(DISTINCT match_key) FILTER (WHERE winner = team) AS "Won",
    COUNT(DISTINCT match_key) FILTER (
        WHERE winner IS NOT NULL AND winner <> team
    ) AS "Lost",
    COUNT(DISTINCT match_key) FILTER (
        WHERE LOWER(COALESCE(outcome_result, '')) = 'tie'
    ) AS "Tied",
    COUNT(DISTINCT match_key) FILTER (
        WHERE LOWER(REPLACE(COALESCE(outcome_result, ''), '_', ' ')) = 'no result'
    ) AS "No result",
    ROUND(
        100.0 * COUNT(DISTINCT match_key) FILTER (WHERE winner = team)
        / NULLIF(COUNT(DISTINCT match_key), 0),
        2
    ) AS "Win percentage"
FROM participations
WHERE (? IS NULL OR EXTRACT(YEAR FROM match_date)::INTEGER = ?)
GROUP BY team
ORDER BY "Won" DESC, "Win percentage" DESC, "Team"
"""


def render() -> None:
    """Render team performance metrics and a sortable franchise table."""
    st.title("Team Analysis")
    st.caption(
        "Franchise results across IPL history. Historical franchise names are "
        "displayed under the current/canonical franchise name."
    )

    try:
        years = get_available_years()
        selected_year = st.selectbox("Calendar year", ["All years", *years])
        year_value = None if selected_year == "All years" else int(selected_year)
        performance = query_curated_database(
            TEAM_PERFORMANCE_SQL, [year_value, year_value]
        )
    except Exception as exc:
        st.error(f"Unable to load team performance: {exc}")
        st.info("Confirm that the curated database and required tables are available.")
        return

    if performance.empty:
        st.warning("No team records are available for this selection.")
        return

    total_matches = int(performance["Matches played"].sum() / 2)
    total_wins = int(performance["Won"].sum())
    best_team = performance.iloc[0]

    metrics = st.columns(3)
    metrics[0].metric("Matches in selection", f"{total_matches:,}")
    metrics[1].metric("Franchises", f"{len(performance):,}")
    metrics[2].metric("Most wins", str(best_team["Team"]))

    st.subheader("Franchise standings")
    st.dataframe(
        performance,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Win percentage": st.column_config.NumberColumn(
                "Win percentage", format="%.2f%%"
            )
        },
    )

    st.subheader("Matches won")
    chart_data = performance.set_index("Team")[["Won"]].sort_values("Won")
    st.bar_chart(chart_data, horizontal=True, height=480)

    st.caption(
        "Win percentage = wins ÷ matches played × 100. Ties and no-results "
        "remain separate and are not counted as losses. Historical aliases are "
        "combined for display; the raw database is unchanged."
    )
