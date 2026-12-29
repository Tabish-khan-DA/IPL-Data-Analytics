"""Franchise-level performance analysis."""
import plotly.graph_objects as go
import streamlit as st

from apps.streamlit.services.database import query_curated_database


TEAM_LOOKUP_CTE = """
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
"""

TEAM_OPTIONS_SQL = TEAM_LOOKUP_CTE + """
SELECT DISTINCT team
FROM participations
ORDER BY team
"""

TEAM_SUMMARY_SQL = TEAM_LOOKUP_CTE + """
SELECT
    COUNT(DISTINCT match_key) AS matches_played,
    COUNT(DISTINCT match_key) FILTER (WHERE winner = team) AS won,
    COUNT(DISTINCT match_key) FILTER (
        WHERE winner IS NOT NULL AND winner <> team
    ) AS lost,
    COUNT(DISTINCT match_key) FILTER (
        WHERE LOWER(COALESCE(outcome_result, '')) = 'tie'
    ) AS tied,
    COUNT(DISTINCT match_key) FILTER (
        WHERE LOWER(REPLACE(COALESCE(outcome_result, ''), '_', ' ')) = 'no result'
    ) AS no_result,
    COUNT(DISTINCT EXTRACT(YEAR FROM match_date)::INTEGER) AS seasons_played,
    ROUND(
        100.0 * COUNT(DISTINCT match_key) FILTER (WHERE winner = team)
        / NULLIF(COUNT(DISTINCT match_key), 0),
        2
    ) AS win_percentage
FROM participations
WHERE team = ?
  AND (? IS NULL OR EXTRACT(YEAR FROM match_date)::INTEGER = ?)
GROUP BY team
"""

SEASON_TREND_SQL = TEAM_LOOKUP_CTE + """
SELECT
    EXTRACT(YEAR FROM match_date)::INTEGER AS season,
    COUNT(DISTINCT match_key) AS matches_played,
    COUNT(DISTINCT match_key) FILTER (WHERE winner = team) AS wins,
    COUNT(DISTINCT match_key) FILTER (
        WHERE winner IS NOT NULL AND winner <> team
    ) AS losses,
    COUNT(DISTINCT match_key) FILTER (
        WHERE LOWER(COALESCE(outcome_result, '')) = 'tie'
    ) AS ties,
    COUNT(DISTINCT match_key) FILTER (
        WHERE LOWER(REPLACE(COALESCE(outcome_result, ''), '_', ' ')) = 'no result'
    ) AS no_results,
    ROUND(
        100.0 * COUNT(DISTINCT match_key) FILTER (WHERE winner = team)
        / NULLIF(COUNT(DISTINCT match_key), 0),
        2
    ) AS win_percentage
FROM participations
WHERE team = ?
  AND (? IS NULL OR EXTRACT(YEAR FROM match_date)::INTEGER = ?)
GROUP BY season
ORDER BY season
"""


def render() -> None:
    """Render selected-franchise record and season-by-season performance."""
    st.title("Team Analysis")
    st.caption(
        "Analyse one IPL franchise across its history or within a selected season. "
        "Historical franchise names are consolidated for display."
    )

    try:
        team_options = query_curated_database(TEAM_OPTIONS_SQL)["team"].tolist()
        if not team_options:
            st.warning("No team records are available in the curated database.")
            return

        years = query_curated_database(
            """
            SELECT DISTINCT EXTRACT(YEAR FROM match_date)::INTEGER AS season
            FROM dim_match
            WHERE match_date IS NOT NULL
            ORDER BY season
            """
        )["season"].astype(int).tolist()

        filters = st.columns(2, gap="large")
        selected_team = filters[0].selectbox("Select team", team_options)
        selected_season = filters[1].selectbox("Select season", ["All seasons", *years])
        season_value = None if selected_season == "All seasons" else int(selected_season)

        summary = query_curated_database(
            TEAM_SUMMARY_SQL, [selected_team, season_value, season_value]
        )
        season_trend = query_curated_database(
            SEASON_TREND_SQL, [selected_team, season_value, season_value]
        )
    except Exception as exc:
        st.error(f"Unable to load team analysis: {exc}")
        st.info("Confirm that the curated database and required tables are available.")
        return

    if summary.empty:
        st.warning("No matches are available for this team and season selection.")
        return

    record = summary.iloc[0]
    st.subheader(f"{selected_team} — {'All seasons' if season_value is None else season_value}")

    metric_rows = [
        ("Seasons played", int(record["seasons_played"])),
        ("Matches played", int(record["matches_played"])),
        ("Won", int(record["won"])),
        ("Lost", int(record["lost"])),
        ("Win percentage", f'{record["win_percentage"]:.2f}%'),
        ("Tied", int(record["tied"])),
        ("No results", int(record["no_result"])),
    ]
    metric_columns = st.columns(4)
    for index, (label, value) in enumerate(metric_rows):
        metric_columns[index % 4].metric(label, value)

    if not season_trend.empty:
        # A season trend is meaningful only when more than one season is selected.
        if season_value is None:
            st.subheader("Season-by-season performance")
            chart = go.Figure()
            chart.add_trace(
                go.Bar(
                    x=season_trend["season"],
                    y=season_trend["wins"],
                    name="Wins",
                    customdata=season_trend[
                        ["matches_played", "losses", "ties", "no_results"]
                    ],
                    hovertemplate=(
                        "Season %{x}<br>Wins: %{y}<br>Matches: %{customdata[0]}"
                        "<br>Losses: %{customdata[1]}<br>Ties: %{customdata[2]}"
                        "<br>No results: %{customdata[3]}<extra></extra>"
                    ),
                )
            )
            chart.update_layout(
                xaxis_title="IPL season",
                yaxis_title="Matches won",
                yaxis=dict(dtick=1, rangemode="tozero"),
                hovermode="x unified",
                showlegend=False,
                margin=dict(l=20, r=20, t=25, b=20),
                height=420,
            )
            st.plotly_chart(chart, use_container_width=True)

        st.subheader("Season record")
        display = season_trend.rename(
            columns={
                "season": "Season",
                "matches_played": "Matches played",
                "wins": "Won",
                "losses": "Lost",
                "ties": "Tied",
                "no_results": "No results",
                "win_percentage": "Win percentage",
            }
        )
        st.dataframe(
            display,
            hide_index=True,
            use_container_width=True,
            column_config={
                "Win percentage": st.column_config.NumberColumn(format="%.2f%%")
            },
        )

    st.caption(
        "Seasons played counts distinct calendar years with at least one match. "
        "Win percentage is wins divided by matches played; ties and no-results "
        "are shown separately and are not counted as wins or losses."
    )
