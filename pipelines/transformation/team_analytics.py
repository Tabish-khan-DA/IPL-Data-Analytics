"""Build reusable team-level analytical tables from curated IPL facts.

Only derived analytics tables are replaced. Core curated facts and raw source
data are never modified by this module.
"""
from __future__ import annotations

from pathlib import Path
import duckdb


TEAM_MATCH_DDL = """
CREATE TABLE fact_team_match_performance AS
WITH match_teams AS (
    SELECT m.match_key, m.match_id, CAST(m.season AS VARCHAR) AS season,
           m.match_date, m.event_stage, m.winner_team_key, m.outcome_result,
           m.eliminator_team_key, bt.team_key, opponent.team_key AS opponent_team_key
    FROM dim_match m
    JOIN bridge_match_team bt ON bt.match_key = m.match_key
    JOIN bridge_match_team opponent
      ON opponent.match_key = bt.match_key AND opponent.team_key <> bt.team_key
),
regular_innings AS (
    SELECT match_key, batting_team_key AS team_key,
           SUM(total_runs) AS runs_scored, SUM(wickets) AS wickets_lost,
           SUM(legal_balls) AS legal_balls_faced
    FROM fact_innings
    WHERE COALESCE(super_over, FALSE) = FALSE
    GROUP BY match_key, batting_team_key
),
delivery_charges AS (
    SELECT match_key, innings_number,
           SUM(total_runs - byes - leg_byes - penalty_runs) AS bowler_runs_conceded
    FROM fact_delivery
    GROUP BY match_key, innings_number
),
bowling_innings AS (
    SELECT i.match_key, i.batting_team_key,
           SUM(i.legal_balls) AS legal_balls_bowled,
           SUM(COALESCE(d.bowler_runs_conceded, 0)) AS bowler_runs_conceded,
           SUM(i.wickets) AS wickets_taken
    FROM fact_innings i
    LEFT JOIN delivery_charges d
      ON d.match_key = i.match_key AND d.innings_number = i.innings_number
    WHERE COALESCE(i.super_over, FALSE) = FALSE
    GROUP BY i.match_key, i.batting_team_key
),
super_innings AS (
    SELECT match_key, innings_number, batting_team_key, total_runs,
           ROW_NUMBER() OVER (
             PARTITION BY match_key ORDER BY innings_number
           ) AS super_innings_order
    FROM fact_innings
    WHERE COALESCE(super_over, FALSE) = TRUE
),
super_round_scores AS (
    -- Cricsheet stores super-over innings in sequence. Pair consecutive innings
    -- into rounds so a second (or later) tie-breaker is not blended with round one.
    SELECT match_key,
           CAST(CEIL(super_innings_order / 2.0) AS INTEGER) AS super_over_round,
           batting_team_key AS team_key,
           SUM(total_runs) AS super_over_runs
    FROM super_innings
    GROUP BY match_key, super_over_round, batting_team_key
),
last_super_round AS (
    SELECT match_key, MAX(super_over_round) AS final_super_over_round,
           MAX(super_over_round) AS super_over_rounds
    FROM super_round_scores
    GROUP BY match_key
),
super_scores AS (
    SELECT r.match_key, r.team_key, r.super_over_runs,
           l.super_over_rounds
    FROM super_round_scores r
    JOIN last_super_round l
      ON l.match_key = r.match_key
     AND l.final_super_over_round = r.super_over_round
),
super_match AS (
    SELECT mt.match_key, mt.team_key,
           COALESCE(own.super_over_runs, 0) AS team_super_over_runs,
           COALESCE(opp.super_over_runs, 0) AS opponent_super_over_runs,
           COALESCE(own.super_over_rounds, opp.super_over_rounds, 0) AS super_over_rounds,
           (own.team_key IS NOT NULL OR opp.team_key IS NOT NULL) AS super_over_played,
           mt.eliminator_team_key
    FROM match_teams mt
    LEFT JOIN super_scores own
      ON own.match_key = mt.match_key AND own.team_key = mt.team_key
    LEFT JOIN super_scores opp
      ON opp.match_key = mt.match_key AND opp.team_key = mt.opponent_team_key
)
SELECT mt.match_key, mt.match_id, mt.season, mt.match_date, mt.event_stage,
       mt.team_key, mt.opponent_team_key,
       CASE
         WHEN mt.winner_team_key = mt.team_key THEN 'WIN'
         WHEN mt.winner_team_key = mt.opponent_team_key THEN 'LOSS'
         WHEN LOWER(COALESCE(mt.outcome_result, '')) = 'tie' THEN 'TIE'
         WHEN LOWER(REPLACE(COALESCE(mt.outcome_result, ''), '_', ' ')) = 'no result' THEN 'NO RESULT'
         ELSE 'UNKNOWN'
       END AS match_result,
       COALESCE(ri.runs_scored, 0) AS runs_scored,
       COALESCE(ri.wickets_lost, 0) AS wickets_lost,
       COALESCE(ri.legal_balls_faced, 0) AS legal_balls_faced,
       COALESCE(bi.bowler_runs_conceded, 0) AS runs_conceded,
       COALESCE(bi.legal_balls_bowled, 0) AS legal_balls_bowled,
       COALESCE(bi.wickets_taken, 0) AS wickets_taken,
       CASE WHEN COALESCE(bi.legal_balls_bowled, 0) > 0
            THEN ROUND(6.0 * bi.bowler_runs_conceded / bi.legal_balls_bowled, 3)
            ELSE NULL END AS economy_rate,
       sm.super_over_played, sm.super_over_rounds,
       sm.team_super_over_runs, sm.opponent_super_over_runs,
       -- Use Cricsheet's explicit eliminator winner for outcomes; score columns
       -- show the final decisive round only, not sums across multiple rounds.
       CASE WHEN sm.super_over_played AND sm.eliminator_team_key = mt.team_key THEN 1 ELSE 0 END AS super_over_won,
       CASE WHEN sm.super_over_played AND sm.eliminator_team_key = mt.opponent_team_key THEN 1 ELSE 0 END AS super_over_lost,
       CASE WHEN sm.super_over_played AND sm.eliminator_team_key IS NULL
                  AND sm.team_super_over_runs = sm.opponent_super_over_runs THEN 1 ELSE 0 END AS super_over_tied
FROM match_teams mt
LEFT JOIN regular_innings ri ON ri.match_key = mt.match_key AND ri.team_key = mt.team_key
LEFT JOIN bowling_innings bi ON bi.match_key = mt.match_key AND bi.batting_team_key = mt.opponent_team_key
LEFT JOIN super_match sm ON sm.match_key = mt.match_key AND sm.team_key = mt.team_key
"""


TEAM_SEASON_DDL = """
CREATE TABLE fact_team_season_performance AS
WITH season_aggregate AS (
    SELECT team_key, season,
           COUNT(*) AS matches_played,
           COUNT(*) FILTER (WHERE match_result = 'WIN') AS wins,
           COUNT(*) FILTER (WHERE match_result = 'LOSS') AS losses,
           COUNT(*) FILTER (WHERE match_result = 'TIE') AS ties,
           COUNT(*) FILTER (WHERE match_result = 'NO RESULT') AS no_results,
           SUM(runs_scored) AS total_runs_scored,
           SUM(wickets_lost) AS total_wickets_lost,
           SUM(wickets_taken) AS total_wickets_taken,
           SUM(runs_conceded) AS total_runs_conceded,
           SUM(legal_balls_bowled) AS total_legal_balls_bowled,
           SUM(legal_balls_faced) AS total_legal_balls_faced,
           AVG(runs_scored) AS average_runs_per_innings,
           SUM(super_over_played::INTEGER) AS super_overs_played,
           SUM(super_over_won) AS super_overs_won,
           SUM(super_over_lost) AS super_overs_lost,
           SUM(super_over_tied) AS super_overs_tied
    FROM fact_team_match_performance
    GROUP BY team_key, season
),
stage_ranked AS (
    SELECT team_key, season,
           MAX(CASE LOWER(TRIM(COALESCE(event_stage, '')))
             WHEN 'final' THEN 100
             WHEN 'qualifier 1' THEN 80 WHEN 'qualifier 2' THEN 80
             WHEN 'eliminator' THEN 70 WHEN 'semi final' THEN 70
             WHEN 'elimination final' THEN 70
             WHEN '3rd place play-off' THEN 60
             WHEN 'playoff' THEN 50 WHEN 'league' THEN 10 ELSE 0 END) AS stage_rank
    FROM fact_team_match_performance
    GROUP BY team_key, season
),
stage_names AS (
    SELECT team_key, season,
           CASE stage_rank WHEN 100 THEN 'Final' WHEN 80 THEN 'Qualifier'
             WHEN 70 THEN 'Eliminator / Semi-final'
             WHEN 60 THEN 'Third-place play-off' WHEN 50 THEN 'Playoffs'
             WHEN 10 THEN 'League stage' ELSE 'Unknown' END AS furthest_stage_reached
    FROM stage_ranked
)
SELECT a.*,
       ROUND(100.0 * a.wins / NULLIF(a.matches_played, 0), 2) AS win_percentage,
       ROUND(100.0 * a.losses / NULLIF(a.matches_played, 0), 2) AS loss_percentage,
       CASE WHEN a.total_legal_balls_bowled > 0
            THEN ROUND(6.0 * a.total_runs_conceded / a.total_legal_balls_bowled, 3)
            ELSE NULL END AS economy_rate,
       CASE WHEN a.total_legal_balls_faced > 0
            THEN ROUND(6.0 * a.total_runs_scored / a.total_legal_balls_faced, 3)
            ELSE NULL END AS run_rate,
       COALESCE(s.furthest_stage_reached, 'Unknown') AS furthest_stage_reached,
       EXISTS (
         SELECT 1 FROM fact_team_match_performance f
         WHERE f.team_key = a.team_key AND f.season = a.season
           AND LOWER(TRIM(COALESCE(f.event_stage, ''))) = 'final'
           AND f.match_result = 'WIN'
       ) AS is_champion
FROM season_aggregate a
LEFT JOIN stage_names s USING (team_key, season)
"""


def build_team_analytics_tables(curated_database_path: str | Path) -> dict[str, int]:
    """Transactionally rebuild derived team-match and team-season tables."""
    path = Path(curated_database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Curated database not found: {path}")
    connection = duckdb.connect(str(path))
    try:
        required = {"dim_match", "bridge_match_team", "fact_innings", "fact_delivery"}
        available = {row[0] for row in connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='main'"
        ).fetchall()}
        missing = required - available
        if missing:
            raise RuntimeError(f"Curated database is missing required tables: {sorted(missing)}")
        connection.execute("BEGIN TRANSACTION")
        connection.execute("DROP TABLE IF EXISTS fact_team_season_performance")
        connection.execute("DROP TABLE IF EXISTS fact_team_match_performance")
        connection.execute(TEAM_MATCH_DDL)
        connection.execute(TEAM_SEASON_DDL)
        duplicate_grain = connection.execute("""
            SELECT COUNT(*) FROM (
              SELECT match_key, team_key FROM fact_team_match_performance
              GROUP BY match_key, team_key HAVING COUNT(*) <> 1
            )
        """).fetchone()[0]
        null_season = connection.execute(
            "SELECT COUNT(*) FROM fact_team_match_performance WHERE season IS NULL"
        ).fetchone()[0]
        if duplicate_grain or null_season:
            raise RuntimeError(
                f"Analytics validation failed: duplicate_grain={duplicate_grain}, null_season={null_season}"
            )
        counts = {
            "fact_team_match_performance": connection.execute(
                "SELECT COUNT(*) FROM fact_team_match_performance"
            ).fetchone()[0],
            "fact_team_season_performance": connection.execute(
                "SELECT COUNT(*) FROM fact_team_season_performance"
            ).fetchone()[0],
        }
        connection.execute("COMMIT")
        return {name: int(count) for name, count in counts.items()}
    except Exception:
        try:
            connection.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        connection.close()
