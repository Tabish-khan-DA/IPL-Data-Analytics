"""Download Cricsheet IPL JSON and preserve every complete source JSON document."""
from datetime import date

from src.paths import RAW_DIR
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

    con.execute("BEGIN TRANSACTION")
    try:
        # The complete original JSON document is the authoritative raw record.
        con.execute("DELETE FROM raw_matches WHERE match_id = ?", [match_id])
        con.execute(
            "INSERT INTO raw_matches VALUES (?, ?, ?, ?)",
            [match_id, item["name"], item["sha256"], item["source_json"]],
        )

        for table in (
            "wicket_fielders", "wickets", "delivery_extras", "deliveries",
            "innings", "match_players", "match_officials", "player_of_match",
            "ingestion_manifest", "matches",
        ):
            con.execute(f"DELETE FROM {table} WHERE match_id = ?", [match_id])

        con.execute(
            "INSERT INTO matches VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                match_id, item["name"], item["sha256"], metadata.get("data_version"),
                metadata.get("revision"),
                str(info.get("season")) if info.get("season") is not None else None,
                info.get("match_type"), info.get("gender"), info.get("city"),
                info.get("venue"), _date((info.get("dates") or [None])[0]),
                info.get("balls_per_over"), info.get("team_type"), toss.get("winner"),
                toss.get("decision"), outcome.get("winner"), next(iter(outcome_by), None),
                next(iter(outcome_by.values()), None), outcome.get("method"), info.get("overs"),
            ],
        )

        for team, players in info.get("players", {}).items():
            for player in players:
                con.execute("INSERT INTO match_players VALUES (?, ?, ?, ?)", [match_id, team, player, None])
        for role, names in info.get("officials", {}).items():
            for name in names:
                con.execute("INSERT INTO match_officials VALUES (?, ?, ?)", [match_id, role, name])
        for player in info.get("player_of_match", []):
            con.execute("INSERT INTO player_of_match VALUES (?, ?)", [match_id, player])

        for innings_number, innings in enumerate(payload.get("innings", []), 1):
            target = innings.get("target", {})
            con.execute(
                "INSERT INTO innings VALUES (?, ?, ?, ?, ?, ?)",
                [match_id, innings_number, innings.get("team"),
                 bool(innings.get("super_over", False)), target.get("runs"), target.get("overs")],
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
                        [match_id, innings_number, delivery_number, int(over.get("over", 0)),
                         ball_in_over, delivery.get("batter"), delivery.get("bowler"),
                         delivery.get("non_striker"), batter_runs, extras_runs, total_runs,
                         batter_runs in (4, 6), batter_runs == 4, batter_runs == 6],
                    )
                    for extra_type, amount in delivery.get("extras", {}).items():
                        con.execute(
                            "INSERT INTO delivery_extras VALUES (?, ?, ?, ?, ?)",
                            [match_id, innings_number, delivery_number, extra_type, int(amount)],
                        )
                    for wicket_number, wicket in enumerate(delivery.get("wickets", []), 1):
                        con.execute(
                            "INSERT INTO wickets VALUES (?, ?, ?, ?, ?, ?)",
                            [match_id, innings_number, delivery_number, wicket_number,
                             wicket.get("player_out"), wicket.get("kind")],
                        )
                        for fielder in wicket.get("fielders", []):
                            name = fielder if isinstance(fielder, str) else fielder.get("name")
                            if name:
                                con.execute(
                                    "INSERT INTO wicket_fielders VALUES (?, ?, ?, ?, ?)",
                                    [match_id, innings_number, delivery_number, wicket_number, name],
                                )

        con.execute(
            "INSERT INTO ingestion_manifest(match_id, source_file, source_sha256, source_revision) VALUES (?, ?, ?, ?)",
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
        initialize_schema(con)
        known = dict(con.execute("SELECT match_id, source_sha256 FROM ingestion_manifest").fetchall())
        raw_known = set(row[0] for row in con.execute("SELECT match_id FROM raw_matches").fetchall())
        # Backfill every existing match into raw_matches, even if its hash is unchanged.
        changed = [
            mid for mid, item in incoming.items()
            if known.get(mid) != item["sha256"] or mid not in raw_known
        ]
        removed = set(known) - set(incoming)

        for match_id in changed:
            ingest_match(con, match_id, incoming[match_id])
        for match_id in removed:
            for table in (
                "raw_matches", "wicket_fielders", "wickets", "delivery_extras", "deliveries",
                "innings", "match_players", "match_officials", "player_of_match",
                "ingestion_manifest", "matches",
            ):
                con.execute(f"DELETE FROM {table} WHERE match_id = ?", [match_id])

        return {
            "archive_matches": len(incoming),
            "inserted_or_updated": len(changed),
            "unchanged": len(incoming) - len(changed),
            "removed": len(removed),
            "raw_json_documents": con.execute("SELECT COUNT(*) FROM raw_matches").fetchone()[0],
        }
    finally:
        con.close()
