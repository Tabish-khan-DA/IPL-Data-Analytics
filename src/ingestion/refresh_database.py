"""Incrementally ingest Cricsheet matches into the local DuckDB database."""
from datetime import date

from src.config import RAW_DIR
from src.database.connection import get_connection
from src.database.schema import initialize_schema
from src.ingestion.download_data import download_ipl_json_archive
from src.ingestion.detect_updates import inspect_archive


def _date(value):
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def ingest_match(con, match_id, item):
    payload = item["payload"]
    info = payload["info"]
    metadata = payload.get("meta", {})
    outcome = info.get("outcome", {})
    outcome_by = outcome.get("by", {})
    toss = info.get("toss", {})
    match_date = _date((info.get("dates") or [None])[0])
    source_season = str(info.get("season")) if info.get("season") is not None else None
    # Match date is authoritative: Cricsheet sometimes labels a season across two years.
    season = str(match_date.year) if match_date else source_season

    con.execute("BEGIN TRANSACTION")
    try:
        child_tables = (
            "wicket_fielders", "wickets", "delivery_extras", "deliveries",
            "innings", "match_players", "match_officials", "player_of_match",
            "ingestion_manifest", "matches",
        )
        for table in child_tables:
            con.execute(f"DELETE FROM {table} WHERE match_id = ?", [match_id])

        con.execute(
            """
            INSERT INTO matches (
                match_id, source_file, source_sha256, data_version, source_revision,
                season, match_type, gender, city, venue, match_date, balls_per_over,
                team_type, toss_winner, toss_decision, winner, outcome_by,
                outcome_value, outcome_method, overs, source_season
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                match_id, item["name"], item["sha256"], metadata.get("data_version"),
                metadata.get("revision"), season, info.get("match_type"),
                info.get("gender"), info.get("city"), info.get("venue"), match_date,
                info.get("balls_per_over"), info.get("team_type"), toss.get("winner"),
                toss.get("decision"), outcome.get("winner"), next(iter(outcome_by), None),
                next(iter(outcome_by.values()), None), outcome.get("method"),
                info.get("overs"), source_season,
            ],
        )

        for team, players in info.get("players", {}).items():
            for player in players:
                con.execute(
                    "INSERT INTO match_players VALUES (?, ?, ?, ?)",
                    [match_id, team, player, None],
                )

        for role, names in info.get("officials", {}).items():
            for name in names:
                con.execute(
                    "INSERT INTO match_officials VALUES (?, ?, ?)",
                    [match_id, role, name],
                )

        for player in info.get("player_of_match", []):
            con.execute("INSERT INTO player_of_match VALUES (?, ?)", [match_id, player])

        for innings_number, innings in enumerate(payload.get("innings", []), 1):
            target = innings.get("target", {})
            con.execute(
                "INSERT INTO innings VALUES (?, ?, ?, ?, ?, ?)",
                [
                    match_id, innings_number, innings.get("team"),
                    bool(innings.get("super_over", False)),
                    target.get("runs"), target.get("overs"),
                ],
            )
            delivery_number = 0
            for over in innings.get("overs", []):
                for ball_in_over, delivery in enumerate(over.get("deliveries", []), 1):
                    delivery_number += 1
                    runs = delivery.get("runs", {})
                    batter_runs = int(runs.get("batter", 0))
                    extras_runs = int(runs.get("extras", 0))
                    total_runs = int(runs.get("total", batter_runs + extras_runs))
                    con.execute(
                        "INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        [
                            match_id, innings_number, delivery_number,
                            int(over.get("over", 0)), ball_in_over,
                            delivery.get("batter"), delivery.get("bowler"),
                            delivery.get("non_striker"), batter_runs, extras_runs,
                            total_runs, batter_runs in (4, 6), batter_runs == 4,
                            batter_runs == 6,
                        ],
                    )
                    for extra_type, amount in delivery.get("extras", {}).items():
                        con.execute(
                            "INSERT INTO delivery_extras VALUES (?, ?, ?, ?, ?)",
                            [match_id, innings_number, delivery_number, extra_type, int(amount)],
                        )
                    for wicket_number, wicket in enumerate(delivery.get("wickets", []), 1):
                        con.execute(
                            "INSERT INTO wickets VALUES (?, ?, ?, ?, ?, ?)",
                            [
                                match_id, innings_number, delivery_number, wicket_number,
                                wicket.get("player_out"), wicket.get("kind"),
                            ],
                        )
                        for fielder in wicket.get("fielders", []):
                            name = fielder if isinstance(fielder, str) else fielder.get("name")
                            if name:
                                con.execute(
                                    "INSERT INTO wicket_fielders VALUES (?, ?, ?, ?, ?)",
                                    [match_id, innings_number, delivery_number, wicket_number, name],
                                )

        con.execute(
            """
            INSERT INTO ingestion_manifest(match_id, source_file, source_sha256, source_revision)
            VALUES (?, ?, ?, ?)
            """,
            [match_id, item["name"], item["sha256"], metadata.get("revision")],
        )
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def refresh_database(force_download=False):
    archive = download_ipl_json_archive(RAW_DIR, force=force_download)
    incoming = inspect_archive(archive)
    con = get_connection()
    try:
        # Also migrates and corrects existing rows, even when Cricsheet has no new files.
        initialize_schema(con)
        known = dict(
            con.execute("SELECT match_id, source_sha256 FROM ingestion_manifest").fetchall()
        )
        changed = [
            match_id for match_id, item in incoming.items()
            if known.get(match_id) != item["sha256"]
        ]
        removed = set(known) - set(incoming)

        for match_id in changed:
            ingest_match(con, match_id, incoming[match_id])

        for match_id in removed:
            for table in (
                "wicket_fielders", "wickets", "delivery_extras", "deliveries",
                "innings", "match_players", "match_officials", "player_of_match",
                "ingestion_manifest", "matches",
            ):
                con.execute(f"DELETE FROM {table} WHERE match_id = ?", [match_id])

        # Reapply after incremental changes; idempotent and inexpensive.
        from src.database.schema import standardize_seasons
        standardize_seasons(con)

        return {
            "archive_matches": len(incoming),
            "inserted_or_updated": len(changed),
            "unchanged": len(incoming) - len(changed),
            "removed": len(removed),
        }
    finally:
        con.close()
