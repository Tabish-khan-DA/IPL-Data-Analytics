"""Team-focused IPL dashboard with historical and selected-season views."""

import plotly.graph_objects as go
import streamlit as st

from apps.streamlit.services.database import query_curated_database


# Historical franchise renames are consolidated so the selector represents
# continuous franchise identities rather than splitting renamed teams.
TEAM_CTE = """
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
        m.match_id,
        m.match_date,
        m.season,
        m.venue_key,
        m.event_stage,
        m.winner_team_key,
        m.outcome_result,
        winner.team AS winner
    FROM bridge_match_team b
    JOIN team_lookup t ON t.team_key = b.team_key
    JOIN dim_match m ON m.match_key = b.match_key
    LEFT JOIN team_lookup winner ON winner.team_key = m.winner_team_key
)
"""

TOURNAMENT_SQL = TEAM_CTE + """
, season_bounds AS (
    SELECT MAX(EXTRACT(YEAR FROM match_date)::INTEGER) AS latest_season
    FROM dim_match
),
final_winners AS (
    SELECT DISTINCT winner.team
    FROM dim_match m
    JOIN team_lookup winner ON winner.team_key = m.winner_team_key
    WHERE LOWER(COALESCE(m.event_stage, '')) = 'final'
)
SELECT
    (SELECT COUNT(DISTINCT team) FROM participations) AS total_teams,
    (SELECT COUNT(DISTINCT EXTRACT(YEAR FROM match_date)) FROM dim_match) AS total_seasons,
    (SELECT COUNT(*) FROM final_winners) AS unique_champions,
    (SELECT COUNT(DISTINCT p.team)
     FROM participations p CROSS JOIN season_bounds s
     WHERE EXTRACT(YEAR FROM p.match_date)::INTEGER = s.latest_season) AS active_teams,
    (SELECT fw.team
     FROM participations p
     JOIN dim_match m ON m.match_key = p.match_key
     JOIN team_lookup fw ON fw.team_key = m.winner_team_key
     CROSS JOIN season_bounds s
     WHERE EXTRACT(YEAR FROM p.match_date)::INTEGER = s.latest_season
       AND LOWER(COALESCE(m.event_stage, '')) = 'final'
     LIMIT 1) AS defending_champion,
    (SELECT latest_season FROM season_bounds) AS latest_season
"""

TEAM_OPTIONS_SQL = TEAM_CTE + """
SELECT DISTINCT team FROM participations ORDER BY team
"""

SEASONS_SQL = """
SELECT DISTINCT EXTRACT(YEAR FROM match_date)::INTEGER AS season
FROM dim_match
WHERE match_date IS NOT NULL
ORDER BY season
"""

TEAM_SUMMARY_SQL = TEAM_CTE + """
, selected_matches AS (
    SELECT * FROM participations WHERE team = ?
),
team_innings AS (
    SELECT
        i.match_key,
        i.total_runs,
        i.wickets,
        i.super_over
    FROM fact_innings i
    JOIN selected_matches sm ON sm.match_key = i.match_key
    JOIN dim_match m ON m.match_key = i.match_key
    JOIN bridge_match_team b ON b.match_key = i.match_key
    JOIN team_lookup t ON t.team_key = b.team_key AND t.team = sm.team
    WHERE i.batting_team_key = b.team_key
),
opponent_innings AS (
    SELECT
        i.match_key,
        i.total_runs,
        i.wickets,
        i.super_over
    FROM fact_innings i
    JOIN selected_matches sm ON sm.match_key = i.match_key
    WHERE i.batting_team_key IS NOT NULL
      AND i.batting_team_key NOT IN (
          SELECT b.team_key
          FROM bridge_match_team b
          JOIN team_lookup t ON t.team_key = b.team_key
          WHERE t.team = sm.team AND b.match_key = sm.match_key
      )
)
SELECT
    COUNT(DISTINCT sm.match_key) AS matches_played,
    COUNT(DISTINCT sm.match_key) FILTER (WHERE sm.winner = sm.team) AS won,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE sm.winner IS NOT NULL AND sm.winner <> sm.team
    ) AS lost,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(COALESCE(sm.outcome_result, '')) = 'tie'
    ) AS tied,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(REPLACE(COALESCE(sm.outcome_result, ''), '_', ' ')) = 'no result'
    ) AS no_result,
    COUNT(DISTINCT EXTRACT(YEAR FROM sm.match_date)::INTEGER) AS seasons_played,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(COALESCE(sm.event_stage, '')) = 'final'
          AND sm.winner = sm.team
    ) AS titles_won,
    ROUND(100.0 * COUNT(DISTINCT sm.match_key) FILTER (WHERE sm.winner = sm.team)
          / NULLIF(COUNT(DISTINCT sm.match_key), 0), 2) AS win_percentage,
    ROUND(AVG(ti.total_runs), 1) AS avg_innings_score,
    ROUND(AVG(ti.wickets), 2) AS avg_wickets_lost,
    COUNT(DISTINCT ti.match_key) FILTER (WHERE ti.super_over) AS super_over_matches
FROM selected_matches sm
LEFT JOIN team_innings ti ON ti.match_key = sm.match_key
"""

SEASON_SUMMARY_SQL = TEAM_CTE + """
, selected_matches AS (
    SELECT * FROM participations
    WHERE team = ? AND EXTRACT(YEAR FROM match_date)::INTEGER = ?
),
team_innings AS (
    -- Aggregate to one row per match before joining, avoiding innings cross-products.
    SELECT i.match_key, SUM(i.total_runs) AS total_runs
    FROM fact_innings i
    JOIN selected_matches sm ON sm.match_key = i.match_key
    JOIN bridge_match_team b ON b.match_key = i.match_key
    JOIN team_lookup t ON t.team_key = b.team_key AND t.team = sm.team
    WHERE i.batting_team_key = b.team_key
    GROUP BY i.match_key
),
opponent_innings AS (
    SELECT i.match_key, SUM(i.wickets) AS wickets
    FROM fact_innings i
    JOIN selected_matches sm ON sm.match_key = i.match_key
    WHERE i.batting_team_key NOT IN (
        SELECT b.team_key
        FROM bridge_match_team b
        JOIN team_lookup t ON t.team_key = b.team_key
        WHERE t.team = sm.team AND b.match_key = sm.match_key
    )
    GROUP BY i.match_key
)
SELECT
    COUNT(DISTINCT sm.match_key) AS matches_played,
    COUNT(DISTINCT sm.match_key) FILTER (WHERE sm.winner = sm.team) AS wins,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE sm.winner IS NOT NULL AND sm.winner <> sm.team
    ) AS losses,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(COALESCE(sm.outcome_result, '')) = 'tie'
    ) AS ties,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(REPLACE(COALESCE(sm.outcome_result, ''), '_', ' ')) = 'no result'
    ) AS no_results,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(COALESCE(sm.event_stage, '')) IN
              ('final', 'qualifier 1', 'qualifier 2', 'eliminator',
               'semi final', 'elimination final', '3rd place play-off')
    ) AS playoff_matches,
    COUNT(DISTINCT sm.match_key) FILTER (
        WHERE LOWER(COALESCE(sm.event_stage, '')) = 'final'
          AND sm.winner = sm.team
    ) AS champion,
    ROUND(100.0 * COUNT(DISTINCT sm.match_key) FILTER (WHERE sm.winner = sm.team)
          / NULLIF(COUNT(DISTINCT sm.match_key), 0), 1) AS win_percentage,
    COALESCE(SUM(ti.total_runs), 0) AS total_runs,
    COALESCE(SUM(oi.wickets), 0) AS wickets_taken
FROM selected_matches sm
LEFT JOIN team_innings ti ON ti.match_key = sm.match_key
LEFT JOIN opponent_innings oi ON oi.match_key = sm.match_key
"""

SEASON_TREND_SQL = TEAM_CTE + """
, team_matches AS (
    SELECT * FROM participations WHERE team = ?
),
team_runs AS (
    SELECT m.match_key, SUM(i.total_runs) AS runs
    FROM team_matches m
    JOIN bridge_match_team b ON b.match_key = m.match_key
    JOIN team_lookup t ON t.team_key = b.team_key AND t.team = m.team
    JOIN fact_innings i ON i.match_key = m.match_key AND i.batting_team_key = b.team_key
    GROUP BY m.match_key
),
opponent_wickets AS (
    SELECT m.match_key, SUM(i.wickets) AS wickets
    FROM team_matches m
    JOIN fact_innings i ON i.match_key = m.match_key
    WHERE i.batting_team_key NOT IN (
        SELECT b.team_key FROM bridge_match_team b
        JOIN team_lookup t ON t.team_key = b.team_key
        WHERE b.match_key = m.match_key AND t.team = m.team
    )
    GROUP BY m.match_key
)
SELECT
    EXTRACT(YEAR FROM m.match_date)::INTEGER AS season,
    COUNT(DISTINCT m.match_key) AS matches,
    COUNT(DISTINCT m.match_key) FILTER (WHERE m.winner = m.team) AS wins,
    COALESCE(SUM(r.runs), 0) AS runs_scored,
    COALESCE(SUM(w.wickets), 0) AS wickets_taken,
    ROUND(100.0 * COUNT(DISTINCT m.match_key) FILTER (WHERE m.winner = m.team)
          / NULLIF(COUNT(DISTINCT m.match_key), 0), 1) AS win_percentage
FROM team_matches m
LEFT JOIN team_runs r ON r.match_key = m.match_key
LEFT JOIN opponent_wickets w ON w.match_key = m.match_key
GROUP BY 1
ORDER BY season
"""

SEASON_MATCH_SQL = TEAM_CTE + """
, team_matches AS (
    SELECT * FROM participations
    WHERE team = ? AND EXTRACT(YEAR FROM match_date)::INTEGER = ?
),
team_scores AS (
    SELECT i.match_key, SUM(i.total_runs) AS runs, SUM(i.wickets) AS wickets
    FROM fact_innings i
    JOIN team_matches tm ON tm.match_key = i.match_key
    JOIN bridge_match_team b ON b.match_key = i.match_key
    JOIN team_lookup t ON t.team_key = b.team_key AND t.team = tm.team
    WHERE i.batting_team_key = b.team_key
    GROUP BY i.match_key
),
opponent_scores AS (
    SELECT i.match_key, SUM(i.total_runs) AS runs, SUM(i.wickets) AS wickets
    FROM fact_innings i
    JOIN team_matches tm ON tm.match_key = i.match_key
    WHERE i.batting_team_key NOT IN (
        SELECT b.team_key
        FROM bridge_match_team b
        JOIN team_lookup t ON t.team_key = b.team_key
        WHERE t.team = tm.team AND b.match_key = tm.match_key
    )
    GROUP BY i.match_key
)
SELECT
    tm.match_id,
    COALESCE(ts.runs, 0) AS team_runs,
    COALESCE(os.runs, 0) AS opponent_runs,
    COALESCE(ts.wickets, 0) AS wickets_lost,
    COALESCE(os.wickets, 0) AS wickets_taken
FROM team_matches tm
LEFT JOIN team_scores ts ON ts.match_key = tm.match_key
LEFT JOIN opponent_scores os ON os.match_key = tm.match_key
ORDER BY tm.match_date, tm.match_id
"""

MATCH_LOG_SQL = TEAM_CTE + """
, team_matches AS (
    SELECT * FROM participations WHERE team = ? AND (? IS NULL OR EXTRACT(YEAR FROM match_date)::INTEGER = ?)
),
opponents AS (
    SELECT b.match_key, STRING_AGG(DISTINCT t.team, ', ' ORDER BY t.team) AS opponent
    FROM bridge_match_team b
    JOIN team_lookup t ON t.team_key = b.team_key
    JOIN team_matches tm ON tm.match_key = b.match_key
    WHERE t.team <> tm.team
    GROUP BY b.match_key
),
scores AS (
    SELECT match_key, SUM(total_runs) AS runs, SUM(wickets) AS wickets
    FROM fact_innings
    GROUP BY match_key
)
SELECT
    tm.match_id,
    tm.match_date,
    v.venue_name AS venue,
    o.opponent,
    CASE
        WHEN tm.winner = tm.team THEN 'WON'
        WHEN tm.winner IS NOT NULL THEN 'LOST'
        WHEN LOWER(COALESCE(tm.outcome_result, '')) = 'tie' THEN 'TIED'
        ELSE 'NO RESULT'
    END AS result,
    tm.event_stage,
    tm.winner AS winner
FROM team_matches tm
LEFT JOIN dim_match m ON m.match_key = tm.match_key
LEFT JOIN dim_venue v ON v.venue_key = m.venue_key
LEFT JOIN opponents o ON o.match_key = tm.match_key
ORDER BY tm.match_date DESC, tm.match_id DESC
"""


def _metric_row(items: list[tuple[str, object]]) -> None:
    """Render one evenly spaced row of KPI cards."""
    slots = st.columns(len(items))
    for slot, (label, value) in zip(slots, items):
        slot.metric(label, value)


def _trend_chart(data, column: str, title: str, y_label: str) -> None:
    """Render a consistent historical trend chart."""
    if data.empty:
        st.info("No season data is available for this team.")
        return
    figure = go.Figure(
        go.Scatter(
            x=data["season"],
            y=data[column],
            mode="lines+markers",
            line=dict(width=2),
            marker=dict(size=6),
            hovertemplate=f"Season %{{x}}<br>{y_label} %{{y:,}}<extra></extra>",
        )
    )
    figure.update_layout(
        title=title,
        height=285,
        margin=dict(l=12, r=12, t=48, b=12),
        xaxis_title="Season",
        yaxis_title=y_label,
    )
    st.plotly_chart(figure, use_container_width=True)


def render() -> None:
    """Render the franchise dashboard using the curated DuckDB."""
    st.title("IPL Teams Analytics Dashboard")
    st.caption("Tournament overview, franchise history and season-by-season performance.")

    try:
        tournament = query_curated_database(TOURNAMENT_SQL).iloc[0]
        teams = query_curated_database(TEAM_OPTIONS_SQL)["team"].tolist()
        seasons = query_curated_database(SEASONS_SQL)["season"].astype(int).tolist()
        if not teams or not seasons:
            st.warning("The curated database does not contain team and season records.")
            return
    except Exception as exc:
        st.error(f"Unable to load the team dashboard: {exc}")
        return

    # Tournament overview: five compact cards across the top of the page.
    st.subheader("Overall IPL tournament")
    _metric_row([
        ("Teams represented", int(tournament["total_teams"])),
        ("Seasons", int(tournament["total_seasons"])),
        ("Unique champions", int(tournament["unique_champions"])),
        ("Teams in latest season", int(tournament["active_teams"])),
        ("Latest champion", tournament["defending_champion"] or "Unavailable"),
    ])

    st.divider()

    # Keep both selectors together, directly above the two analytical panels.
    selector_team, selector_season = st.columns([1.15, 1])
    selected_team = selector_team.selectbox("Select IPL team", teams)
    season_options = ["All seasons", *seasons[::-1]]
    selected_season = selector_season.selectbox(
        "Select season",
        season_options,
        index=1 if len(season_options) > 1 else 0,
    )
    season_value = None if selected_season == "All seasons" else int(selected_season)

    try:
        history = query_curated_database(TEAM_SUMMARY_SQL, [selected_team]).iloc[0]
        trend = query_curated_database(SEASON_TREND_SQL, [selected_team])
        season_record = None
        season_match_performance = None
        if season_value is not None:
            season_record = query_curated_database(
                SEASON_SUMMARY_SQL, [selected_team, season_value]
            ).iloc[0]
            season_match_performance = query_curated_database(
                SEASON_MATCH_SQL, [selected_team, season_value]
            )
        matches = query_curated_database(
            MATCH_LOG_SQL, [selected_team, season_value, season_value]
        )
    except Exception as exc:
        st.error(f"Unable to calculate the selected team's record: {exc}")
        return

    # Side-by-side franchise history and selected-season performance.
    historical_panel, seasonal_panel = st.columns([1.15, 1], gap="large")

    with historical_panel:
        with st.container(border=True):
            st.subheader(f"{selected_team} — all-time record")
            _metric_row([
                ("Seasons played", int(history["seasons_played"] or 0)),
                ("IPL titles", int(history["titles_won"] or 0)),
                ("Matches", int(history["matches_played"] or 0)),
            ])
            _metric_row([
                ("Wins", int(history["won"] or 0)),
                ("Losses", int(history["lost"] or 0)),
                ("Win rate", f'{float(history["win_percentage"] or 0):.1f}%'),
            ])
            _metric_row([
                ("Ties", int(history["tied"] or 0)),
                ("No results", int(history["no_result"] or 0)),
                ("Super-over matches", int(history["super_over_matches"] or 0)),
            ])
            _metric_row([
                ("Avg. runs per innings", f'{float(history["avg_innings_score"] or 0):.1f}'),
                ("Avg. wickets lost", f'{float(history["avg_wickets_lost"] or 0):.2f}'),
            ])

    with seasonal_panel:
        with st.container(border=True):
            label = "All seasons" if season_value is None else str(season_value)
            st.subheader(f"Season performance — {label}")
            if season_record is None:
                st.info("Select a season to see its performance summary.")
            else:
                _metric_row([
                    ("Matches", int(season_record["matches_played"] or 0)),
                    ("Wins", int(season_record["wins"] or 0)),
                    ("Losses", int(season_record["losses"] or 0)),
                ])
                _metric_row([
                    ("Win rate", f'{float(season_record["win_percentage"] or 0):.1f}%'),
                    ("Playoff matches", int(season_record["playoff_matches"] or 0)),
                    ("IPL champion", "Yes" if int(season_record["champion"] or 0) else "No"),
                ])
                _metric_row([
                    ("Runs scored", f'{int(season_record["total_runs"] or 0):,}'),
                    ("Wickets taken", int(season_record["wickets_taken"] or 0)),
                ])
                _metric_row([
                    ("Ties", int(season_record["ties"] or 0)),
                    ("No results", int(season_record["no_results"] or 0)),
                ])

    st.divider()

    # Match the reference's balanced chart grid without fabricating unavailable metrics.
    chart_left, chart_right = st.columns(2, gap="large")
    with chart_left:
        _trend_chart(trend, "runs_scored", "Runs scored by season", "Runs")
        _trend_chart(trend, "wickets_taken", "Wickets taken by season", "Wickets")

    with chart_right:
        if season_value is None:
            st.info("Choose a season to display match-by-match comparisons.")
        elif season_match_performance is None or season_match_performance.empty:
            st.info("No match-level innings data is available for this season.")
        else:
            st.subheader("Runs scored vs opponent")
            figure = go.Figure()
            figure.add_bar(
                x=season_match_performance["match_id"],
                y=season_match_performance["team_runs"],
                name="Team runs",
            )
            figure.add_bar(
                x=season_match_performance["match_id"],
                y=season_match_performance["opponent_runs"],
                name="Opponent runs",
            )
            figure.update_layout(
                barmode="group",
                height=285,
                margin=dict(l=12, r=12, t=48, b=12),
                xaxis_title="Match ID",
                yaxis_title="Runs",
            )
            st.plotly_chart(figure, use_container_width=True)

            st.subheader("Wickets taken vs lost")
            figure = go.Figure()
            figure.add_bar(
                x=season_match_performance["match_id"],
                y=season_match_performance["wickets_taken"],
                name="Wickets taken",
            )
            figure.add_bar(
                x=season_match_performance["match_id"],
                y=season_match_performance["wickets_lost"],
                name="Wickets lost",
            )
            figure.update_layout(
                barmode="group",
                height=285,
                margin=dict(l=12, r=12, t=48, b=12),
                xaxis_title="Match ID",
                yaxis_title="Wickets",
            )
            st.plotly_chart(figure, use_container_width=True)

    st.divider()

    # Bottom row: all-time outcomes beside the season-by-season record.
    outcomes_panel, season_table_panel = st.columns([1, 1.6], gap="large")
    with outcomes_panel:
        st.subheader("All-time match outcomes")
        outcome_values = [
            ("Won", int(history["won"] or 0)),
            ("Lost", int(history["lost"] or 0)),
            ("Tied", int(history["tied"] or 0)),
            ("No result", int(history["no_result"] or 0)),
        ]
        figure = go.Figure(
            go.Pie(
                labels=[item[0] for item in outcome_values],
                values=[item[1] for item in outcome_values],
                hole=0.58,
                textinfo="label+percent",
            )
        )
        figure.update_layout(
            height=310,
            margin=dict(l=10, r=10, t=20, b=10),
            showlegend=False,
        )
        st.plotly_chart(figure, use_container_width=True)

    with season_table_panel:
        st.subheader("Season-by-season team record")
        if trend.empty:
            st.info("No season records are available.")
        else:
            display = trend.rename(columns={
                "season": "Season",
                "matches": "Matches",
                "wins": "Wins",
                "runs_scored": "Runs scored",
                "wickets_taken": "Wickets taken",
                "win_percentage": "Win rate (%)",
            })
            st.dataframe(display, hide_index=True, use_container_width=True)

    st.divider()
    st.subheader("Match log")
    if matches.empty:
        st.info("No matches found for this team and season selection.")
    else:
        log = matches.rename(columns={
            "match_id": "Match ID",
            "match_date": "Date",
            "venue": "Venue",
            "opponent": "Opponent",
            "result": "Result",
            "event_stage": "Tournament stage",
            "winner": "Winner",
        })
        st.dataframe(log, hide_index=True, use_container_width=True)

    st.caption(
        "Historical franchise names are consolidated for display. Win rate is wins "
        "divided by matches played; ties and no-results remain separate. "
        "Playoff matches use Cricsheet's event-stage field."
    )
