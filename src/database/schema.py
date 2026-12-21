"""DuckDB schema, including an unmodified text copy of every source JSON file."""
from src.database.connection import get_connection

DDL = """
CREATE TABLE IF NOT EXISTS raw_matches(
    match_id VARCHAR PRIMARY KEY,
    source_file VARCHAR NOT NULL,
    source_sha256 VARCHAR NOT NULL,
    source_json VARCHAR NOT NULL
);
CREATE TABLE IF NOT EXISTS matches(
    match_id VARCHAR PRIMARY KEY, source_file VARCHAR, source_sha256 VARCHAR,
    data_version VARCHAR, source_revision INTEGER, season VARCHAR,
    match_type VARCHAR, gender VARCHAR, city VARCHAR, venue VARCHAR,
    match_date DATE, balls_per_over INTEGER, team_type VARCHAR,
    toss_winner VARCHAR, toss_decision VARCHAR, winner VARCHAR,
    outcome_by VARCHAR, outcome_value INTEGER, outcome_method VARCHAR, overs INTEGER
);
CREATE TABLE IF NOT EXISTS innings(match_id VARCHAR, innings_number INTEGER, batting_team VARCHAR, is_super_over BOOLEAN, target_runs INTEGER, target_overs DOUBLE, PRIMARY KEY(match_id, innings_number));
CREATE TABLE IF NOT EXISTS deliveries(match_id VARCHAR, innings_number INTEGER, delivery_number INTEGER, over_number INTEGER, ball_in_over INTEGER, batter VARCHAR, bowler VARCHAR, non_striker VARCHAR, batter_runs INTEGER, extras_runs INTEGER, total_runs INTEGER, is_boundary BOOLEAN, is_four BOOLEAN, is_six BOOLEAN, PRIMARY KEY(match_id, innings_number, delivery_number));
CREATE TABLE IF NOT EXISTS delivery_extras(match_id VARCHAR, innings_number INTEGER, delivery_number INTEGER, extra_type VARCHAR, runs INTEGER);
CREATE TABLE IF NOT EXISTS wickets(match_id VARCHAR, innings_number INTEGER, delivery_number INTEGER, wicket_number INTEGER, player_out VARCHAR, dismissal_kind VARCHAR);
CREATE TABLE IF NOT EXISTS wicket_fielders(match_id VARCHAR, innings_number INTEGER, delivery_number INTEGER, wicket_number INTEGER, fielder VARCHAR);
CREATE TABLE IF NOT EXISTS match_players(match_id VARCHAR, team VARCHAR, player VARCHAR, player_role VARCHAR);
CREATE TABLE IF NOT EXISTS match_officials(match_id VARCHAR, official_role VARCHAR, official_name VARCHAR);
CREATE TABLE IF NOT EXISTS player_of_match(match_id VARCHAR, player VARCHAR);
CREATE TABLE IF NOT EXISTS ingestion_manifest(match_id VARCHAR PRIMARY KEY, source_file VARCHAR, source_sha256 VARCHAR, source_revision INTEGER, ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE OR REPLACE VIEW v_delivery_summary AS
SELECT d.*, i.batting_team, m.season, m.match_date, m.venue, m.city
FROM deliveries d JOIN innings i USING(match_id, innings_number)
JOIN matches m USING(match_id);
"""


def initialize_schema(connection=None):
    own = connection is None
    con = connection or get_connection()
    try:
        con.execute(DDL)
    finally:
        if own:
            con.close()
