"""Team analytics dashboard powered by reusable curated analytical tables."""
import plotly.graph_objects as go
import streamlit as st

from apps.streamlit.services.database import query_curated_database


TEAM_OPTIONS_SQL = """
SELECT DISTINCT t.team_name AS team
FROM fact_team_season_performance s
JOIN dim_team t ON t.team_key = s.team_key
ORDER BY team
"""

SEASON_OPTIONS_SQL = """
SELECT DISTINCT season
FROM fact_team_season_performance
ORDER BY TRY_CAST(REGEXP_EXTRACT(CAST(season AS VARCHAR), '^[0-9]{4}') AS INTEGER) DESC, season DESC
"""

ALL_TIME_SQL = """
SELECT
    COUNT(*) AS matches_played,
    COUNT(*) FILTER (WHERE match_result = 'WIN') AS wins,
    COUNT(*) FILTER (WHERE match_result = 'LOSS') AS losses,
    COUNT(*) FILTER (WHERE match_result = 'TIE') AS ties,
    COUNT(*) FILTER (WHERE match_result = 'NO RESULT') AS no_results,
    COUNT(DISTINCT season) AS seasons_played,
    SUM(runs_scored) AS total_runs_scored,
    SUM(wickets_taken) AS total_wickets_taken,
    SUM(wickets_lost) AS total_wickets_lost,
    SUM(runs_conceded) AS total_runs_conceded,
    SUM(legal_balls_bowled) AS total_legal_balls_bowled,
    AVG(runs_scored) AS average_runs_per_innings,
    SUM(super_over_played::INTEGER) AS super_overs_played,
    SUM(super_over_won) AS super_overs_won,
    SUM(super_over_lost) AS super_overs_lost,
    SUM(super_over_tied) AS super_overs_tied,
    ROUND(100.0 * COUNT(*) FILTER (WHERE match_result = 'WIN') / NULLIF(COUNT(*), 0), 2) AS win_percentage,
    CASE WHEN SUM(legal_balls_bowled) > 0
         THEN ROUND(6.0 * SUM(runs_conceded) / SUM(legal_balls_bowled), 3)
         ELSE NULL END AS economy_rate
FROM fact_team_match_performance f
JOIN dim_team t ON t.team_key = f.team_key
WHERE t.team_name = ?
"""

SEASON_SQL = """
SELECT s.*, t.team_name
FROM fact_team_season_performance s
JOIN dim_team t ON t.team_key = s.team_key
WHERE t.team_name = ? AND s.season = ?
"""

SEASON_TREND_SQL = """
SELECT s.season, s.matches_played, s.wins, s.losses, s.ties, s.no_results,
       s.total_runs_scored, s.total_wickets_taken, s.win_percentage,
       s.loss_percentage, s.economy_rate, s.average_runs_per_innings,
       s.super_overs_played, s.super_overs_won, s.super_overs_lost,
       s.furthest_stage_reached, s.is_champion
FROM fact_team_season_performance s
JOIN dim_team t ON t.team_key = s.team_key
WHERE t.team_name = ?
ORDER BY s.season
"""

MATCH_LOG_SQL = """
SELECT f.match_date, f.season, f.match_id,
       opponent.team_name AS opponent,
       f.match_result AS result,
       f.event_stage AS tournament_stage,
       f.runs_scored, f.runs_conceded,
       f.wickets_taken, f.wickets_lost,
       f.economy_rate,
       f.super_over_played, f.super_over_won, f.super_over_lost
FROM fact_team_match_performance f
JOIN dim_team team ON team.team_key = f.team_key
JOIN dim_team opponent ON opponent.team_key = f.opponent_team_key
WHERE team.team_name = ? AND (? IS NULL OR f.season = ?)
ORDER BY f.match_date, f.match_id
"""


def _metric_row(items: list[tuple[str, object]]) -> None:
    """Render a compact row of labelled KPI values."""
    columns = st.columns(len(items))
    for column, (label, value) in zip(columns, items):
        column.metric(label, value)


def _number(value, digits: int = 0) -> str:
    """Format nullable numeric values without displaying NaN."""
    if value is None:
        return "—"
    try:
        if value != value:
            return "—"
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return "—"


def _trend_chart(data, field: str, title: str, y_title: str) -> None:
    """Plot one season-level measure using the analytical season grain."""
    if data.empty:
        st.info("No season records are available.")
        return
    figure = go.Figure(go.Scatter(
        x=data["season"], y=data[field], mode="lines+markers",
        hovertemplate=f"Season %{{x}}<br>{y_title}: %{{y:,.1f}}<extra></extra>",
    ))
    figure.update_layout(
        title=title, height=300, margin=dict(l=12, r=12, t=48, b=12),
        xaxis_title="Season", yaxis_title=y_title,
    )
    st.plotly_chart(figure, use_container_width=True)


def render() -> None:
    """Render all-time, season-level and match-level team performance."""
    st.title("IPL Team Analytics")
    st.caption("Franchise performance calculated from curated team-match and team-season facts.")

    try:
        teams = query_curated_database(TEAM_OPTIONS_SQL)["team"].tolist()
        seasons = query_curated_database(SEASON_OPTIONS_SQL)["season"].astype(str).tolist()
    except Exception as exc:
        st.error(f"Team analytics tables are unavailable. Build them first: {exc}")
        return
    if not teams or not seasons:
        st.warning("No team-season analytical records were found.")
        return

    team_col, season_col = st.columns([1.4, 1])
    selected_team = team_col.selectbox("Team", teams)
    season_choices = ["All seasons", *seasons]
    selected_season = season_col.selectbox("Season", season_choices, index=0)
    season_value = None if selected_season == "All seasons" else str(selected_season)

    try:
        all_time = query_curated_database(ALL_TIME_SQL, [selected_team]).iloc[0]
        trend = query_curated_database(SEASON_TREND_SQL, [selected_team])
        season_data = None
        if season_value is not None:
            result = query_curated_database(SEASON_SQL, [selected_team, season_value])
            season_data = result.iloc[0] if not result.empty else None
        match_log = query_curated_database(
            MATCH_LOG_SQL, [selected_team, season_value, season_value]
        )
    except Exception as exc:
        st.error(f"Unable to calculate team performance: {exc}")
        return

    st.subheader(f"{selected_team} — all-time record")
    _metric_row([
        ("Seasons played", _number(all_time["seasons_played"])),
        ("IPL titles", _number(trend["is_champion"].sum())),
        ("Matches played", _number(all_time["matches_played"])),
        ("Wins", _number(all_time["wins"])),
        ("Losses", _number(all_time["losses"])),
    ])
    _metric_row([
        ("Win percentage", f'{_number(all_time["win_percentage"], 2)}%'),
        ("Ties", _number(all_time["ties"])),
        ("No results", _number(all_time["no_results"])),
        ("Average runs / innings", _number(all_time["average_runs_per_innings"], 1)),
        ("Wickets taken", _number(all_time["total_wickets_taken"])),
    ])
    _metric_row([
        ("Economy rate", _number(all_time["economy_rate"], 3)),
        ("Super overs played", _number(all_time["super_overs_played"])),
        ("Super overs won", _number(all_time["super_overs_won"])),
        ("Super overs lost", _number(all_time["super_overs_lost"])),
        ("Super overs tied", _number(all_time["super_overs_tied"])),
    ])

    st.divider()
    st.subheader("Season performance")
    if season_data is None:
        st.info("Select a season to see its detailed performance.")
    else:
        _metric_row([
            ("Matches", _number(season_data["matches_played"])),
            ("Wins", _number(season_data["wins"])),
            ("Losses", _number(season_data["losses"])),
            ("Win %", f'{_number(season_data["win_percentage"], 2)}%'),
            ("Loss %", f'{_number(season_data["loss_percentage"], 2)}%'),
        ])
        _metric_row([
            ("Ties", _number(season_data["ties"])),
            ("No results", _number(season_data["no_results"])),
            ("Runs scored", _number(season_data["total_runs_scored"])),
            ("Wickets taken", _number(season_data["total_wickets_taken"])),
            ("Average runs / innings", _number(season_data["average_runs_per_innings"], 1)),
        ])
        _metric_row([
            ("Economy rate", _number(season_data["economy_rate"], 3)),
            ("Super overs", _number(season_data["super_overs_played"])),
            ("Super overs won", _number(season_data["super_overs_won"])),
            ("Super overs lost", _number(season_data["super_overs_lost"])),
            ("Champion", "Yes" if bool(season_data["is_champion"]) else "No"),
        ])
        st.write(f"**Furthest tournament stage:** {season_data['furthest_stage_reached']}")

    st.divider()
    left, right = st.columns(2, gap="large")
    with left:
        _trend_chart(trend, "total_runs_scored", "Runs scored by season", "Runs")
    with right:
        _trend_chart(trend, "total_wickets_taken", "Wickets taken by season", "Wickets")

    st.subheader("Season-by-season record")
    season_display = trend.rename(columns={
        "season": "Season", "matches_played": "Matches", "wins": "Wins",
        "losses": "Losses", "ties": "Ties", "no_results": "No results",
        "total_runs_scored": "Runs scored", "total_wickets_taken": "Wickets taken",
        "win_percentage": "Win %", "loss_percentage": "Loss %",
        "economy_rate": "Economy", "average_runs_per_innings": "Avg runs / innings",
        "super_overs_played": "Super overs", "super_overs_won": "Super overs won",
        "super_overs_lost": "Super overs lost",
        "furthest_stage_reached": "Furthest stage", "is_champion": "Champion",
    })
    st.dataframe(season_display, hide_index=True, use_container_width=True)

    st.subheader("Match-by-match record")
    if match_log.empty:
        st.info("No match records found for this selection.")
    else:
        display = match_log.rename(columns={
            "match_date": "Date", "season": "Season", "match_id": "Match ID",
            "opponent": "Opponent", "result": "Result",
            "tournament_stage": "Tournament stage", "runs_scored": "Runs scored",
            "runs_conceded": "Runs conceded", "wickets_taken": "Wickets taken",
            "wickets_lost": "Wickets lost", "economy_rate": "Economy",
            "super_over_played": "Super over", "super_over_won": "Super over won",
            "super_over_lost": "Super over lost",
        })
        st.dataframe(display, hide_index=True, use_container_width=True)
