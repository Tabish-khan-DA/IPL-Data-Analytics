"""Download Cricsheet IPL JSON and preserve every source section in raw DuckDB."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

import duckdb

from connectors.cricsheet.downloader import (
    DEFAULT_DATA_ROOT,
    download_ipl_archive,
    download_register_data,
)

RAW_DATABASE_NAME = "raw_ipl.duckdb"
RAW_MATCHES_TABLE = "raw_matches"
RAW_SCHEMA_VERSION = 2
REGISTER_SCHEMA_VERSION = 1

# Every source-derived table is deliberately raw: no business cleaning, filtering,
# deduplication across source rows, or analytical interpretation is performed here.
TABLE_DDL = (
    """
    CREATE TABLE IF NOT EXISTS raw_matches (
        source_file VARCHAR PRIMARY KEY,
        match_id VARCHAR NOT NULL,
        raw_json JSON NOT NULL,
        source_sha256 VARCHAR NOT NULL,
        loaded_at_utc TIMESTAMP WITH TIME ZONE NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_ingestion_state (
        source_file VARCHAR PRIMARY KEY,
        match_id VARCHAR NOT NULL,
        source_sha256 VARCHAR NOT NULL,
        schema_version INTEGER NOT NULL,
        extracted_at_utc TIMESTAMP WITH TIME ZONE NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_metadata (
        match_id VARCHAR,
        data_version VARCHAR,
        created VARCHAR,
        revision INTEGER,
        meta_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_info (
        match_id VARCHAR,
        balls_per_over INTEGER,
        city VARCHAR,
        gender VARCHAR,
        match_type VARCHAR,
        match_type_number INTEGER,
        overs INTEGER,
        season VARCHAR,
        team_type VARCHAR,
        venue VARCHAR,
        info_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_dates (
        match_id VARCHAR,
        date_order INTEGER,
        match_date VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_teams (
        match_id VARCHAR,
        team_order INTEGER,
        team_name VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_player_of_match (
        match_id VARCHAR,
        player_order INTEGER,
        player_name VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_players (
        match_id VARCHAR,
        team_name VARCHAR,
        player_order INTEGER,
        player_name VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_officials (
        match_id VARCHAR,
        official_role VARCHAR,
        official_order INTEGER,
        official_name VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_registry (
        match_id VARCHAR,
        registry_type VARCHAR,
        entity_name VARCHAR,
        registry_id VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_events (
        match_id VARCHAR,
        event_name VARCHAR,
        match_number INTEGER,
        event_group VARCHAR,
        event_stage VARCHAR,
        event_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_outcomes (
        match_id VARCHAR,
        winner VARCHAR,
        result VARCHAR,
        bowl_out VARCHAR,
        eliminator VARCHAR,
        method VARCHAR,
        margin_innings INTEGER,
        margin_runs INTEGER,
        margin_wickets INTEGER,
        outcome_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_tosses (
        match_id VARCHAR,
        winner VARCHAR,
        decision VARCHAR,
        uncontested BOOLEAN,
        toss_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_bowl_outs (
        match_id VARCHAR,
        attempt_order INTEGER,
        bowler VARCHAR,
        outcome VARCHAR,
        bowl_out_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_supersubs (
        match_id VARCHAR,
        team_name VARCHAR,
        player_name VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_match_missing (
        match_id VARCHAR,
        missing_order INTEGER,
        missing_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_innings (
        match_id VARCHAR,
        innings_number INTEGER,
        batting_team VARCHAR,
        declared BOOLEAN,
        forfeited BOOLEAN,
        super_over BOOLEAN,
        innings_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_innings_absent_hurt (
        match_id VARCHAR,
        innings_number INTEGER,
        player_order INTEGER,
        player_name VARCHAR
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_innings_penalty_runs (
        match_id VARCHAR,
        innings_number INTEGER,
        runs_pre INTEGER,
        runs_post INTEGER,
        penalty_runs_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_innings_targets (
        match_id VARCHAR,
        innings_number INTEGER,
        target_overs DOUBLE,
        target_runs INTEGER,
        target_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_innings_powerplays (
        match_id VARCHAR,
        innings_number INTEGER,
        powerplay_order INTEGER,
        from_delivery DOUBLE,
        to_delivery DOUBLE,
        powerplay_type VARCHAR,
        powerplay_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_innings_miscounted_overs (
        match_id VARCHAR,
        innings_number INTEGER,
        over_identifier VARCHAR,
        balls DOUBLE,
        umpire VARCHAR,
        miscounted_over_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_overs (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        over_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_deliveries (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        delivery_number INTEGER,
        actual_delivery VARCHAR,
        batter VARCHAR,
        bowler VARCHAR,
        non_striker VARCHAR,
        batter_runs INTEGER,
        extras_runs INTEGER,
        total_runs INTEGER,
        non_boundary BOOLEAN,
        delivery_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_delivery_extras (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        delivery_number INTEGER,
        extra_type VARCHAR,
        extra_runs INTEGER
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_delivery_reviews (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        delivery_number INTEGER,
        requesting_team VARCHAR,
        umpire VARCHAR,
        batter VARCHAR,
        decision VARCHAR,
        umpires_call BOOLEAN,
        review_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_delivery_replacements (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        delivery_number INTEGER,
        replacement_type VARCHAR,
        replacement_order INTEGER,
        player_in VARCHAR,
        player_out VARCHAR,
        reason VARCHAR,
        team_name VARCHAR,
        role_name VARCHAR,
        replacement_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_wickets (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        delivery_number INTEGER,
        wicket_number INTEGER,
        dismissal_kind VARCHAR,
        player_out VARCHAR,
        wicket_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_wicket_fielders (
        match_id VARCHAR,
        innings_number INTEGER,
        over_number INTEGER,
        delivery_number INTEGER,
        wicket_number INTEGER,
        fielder_order INTEGER,
        fielder_name VARCHAR,
        fielder_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_cricsheet_people_registry (
        identifier VARCHAR,
        name VARCHAR,
        unique_name VARCHAR,
        external_ids_json JSON,
        raw_row_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_cricsheet_person_name_variants (
        identifier VARCHAR,
        name VARCHAR,
        raw_row_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_cricsheet_venue_registry (
        identifier VARCHAR,
        name VARCHAR,
        unique_name VARCHAR,
        external_ids_json JSON,
        raw_row_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_cricsheet_venue_name_variants (
        identifier VARCHAR,
        name VARCHAR,
        raw_row_json JSON
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw_register_state (
        source_file VARCHAR PRIMARY KEY,
        source_url VARCHAR NOT NULL,
        source_sha256 VARCHAR NOT NULL,
        schema_version INTEGER NOT NULL,
        source_row_count BIGINT NOT NULL,
        extracted_at_utc TIMESTAMP WITH TIME ZONE NOT NULL
    )
    """,
)

EXTRACTED_TABLES = (
    "raw_match_metadata",
    "raw_match_info",
    "raw_match_dates",
    "raw_match_teams",
    "raw_match_player_of_match",
    "raw_match_players",
    "raw_match_officials",
    "raw_match_registry",
    "raw_match_events",
    "raw_match_outcomes",
    "raw_match_tosses",
    "raw_match_bowl_outs",
    "raw_match_supersubs",
    "raw_match_missing",
    "raw_innings",
    "raw_innings_absent_hurt",
    "raw_innings_penalty_runs",
    "raw_innings_targets",
    "raw_innings_powerplays",
    "raw_innings_miscounted_overs",
    "raw_overs",
    "raw_deliveries",
    "raw_delivery_extras",
    "raw_delivery_reviews",
    "raw_delivery_replacements",
    "raw_wickets",
    "raw_wicket_fielders",
)

REGISTER_TABLES = (
    "raw_cricsheet_people_registry",
    "raw_cricsheet_person_name_variants",
    "raw_cricsheet_venue_registry",
    "raw_cricsheet_venue_name_variants",
    "raw_register_state",
)

JSON_COLUMNS = {
    "raw_match_metadata": {"meta_json"},
    "raw_match_info": {"info_json"},
    "raw_match_events": {"event_json"},
    "raw_match_outcomes": {"outcome_json"},
    "raw_match_tosses": {"toss_json"},
    "raw_match_bowl_outs": {"bowl_out_json"},
    "raw_match_missing": {"missing_json"},
    "raw_innings": {"innings_json"},
    "raw_innings_penalty_runs": {"penalty_runs_json"},
    "raw_innings_targets": {"target_json"},
    "raw_innings_powerplays": {"powerplay_json"},
    "raw_innings_miscounted_overs": {"miscounted_over_json"},
    "raw_overs": {"over_json"},
    "raw_deliveries": {"delivery_json"},
    "raw_delivery_reviews": {"review_json"},
    "raw_delivery_replacements": {"replacement_json"},
    "raw_wickets": {"wicket_json"},
    "raw_wicket_fielders": {"fielder_json"},
}


def _sha256_file(path: Path) -> str:
    """Return a stable SHA-256 checksum for a source JSON file."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_text(value: Any) -> str | None:
    """Serialize a JSON section without dropping optional or nested source fields."""
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _as_int(value: Any) -> int | None:
    """Convert an optional numeric source value to an integer without inventing one."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _as_float(value: Any) -> float | None:
    """Convert an optional numeric source value to a floating-point value."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _as_dict(value: Any, field_name: str) -> dict[str, Any]:
    """Validate a source object instead of silently ignoring an unexpected shape."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"Expected an object for {field_name}, got {type(value).__name__}.")
    return value


def _as_list(value: Any, field_name: str) -> list[Any]:
    """Validate a source array instead of silently discarding malformed entries."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"Expected an array for {field_name}, got {type(value).__name__}.")
    return value


def _insert_rows(
    connection: duckdb.DuckDBPyConnection,
    table_name: str,
    columns: Sequence[str],
    rows: list[tuple[Any, ...]],
) -> None:
    """Insert one extracted section in a batch, casting preserved JSON text as JSON."""
    if not rows:
        return

    json_columns = JSON_COLUMNS.get(table_name, set())
    placeholders = ", ".join(
        "?::JSON" if column in json_columns else "?"
        for column in columns
    )
    column_sql = ", ".join(columns)
    connection.executemany(
        f"INSERT INTO {table_name} ({column_sql}) VALUES ({placeholders})",
        rows,
    )


def _extract_match_rows(match_id: str, payload: dict[str, Any]) -> dict[str, list[tuple[Any, ...]]]:
    """Extract every documented Cricsheet JSON section while retaining parent JSON."""
    rows: dict[str, list[tuple[Any, ...]]] = {
        table_name: [] for table_name in EXTRACTED_TABLES
    }
    meta = _as_dict(payload.get("meta"), "meta")
    info = _as_dict(payload.get("info"), "info")
    innings_list = _as_list(payload.get("innings"), "innings")

    # Keep complete top-level metadata and match information as JSON alongside
    # convenient raw columns. Unknown future fields therefore remain available.
    rows["raw_match_metadata"].append(
        (
            match_id,
            meta.get("data_version"),
            meta.get("created"),
            _as_int(meta.get("revision")),
            _json_text(meta),
        )
    )
    rows["raw_match_info"].append(
        (
            match_id,
            _as_int(info.get("balls_per_over")),
            info.get("city"),
            info.get("gender"),
            info.get("match_type"),
            _as_int(info.get("match_type_number")),
            _as_int(info.get("overs")),
            str(info["season"]) if info.get("season") is not None else None,
            info.get("team_type"),
            info.get("venue"),
            _json_text(info),
        )
    )

    # Match-level arrays and objects: dates, teams, awards, officials, registry,
    # event details, outcome, toss, bowl-outs, supersubs, and known missing data.
    for date_order, match_date in enumerate(_as_list(info.get("dates"), "info.dates"), start=1):
        rows["raw_match_dates"].append((match_id, date_order, str(match_date)))

    for team_order, team_name in enumerate(_as_list(info.get("teams"), "info.teams"), start=1):
        rows["raw_match_teams"].append((match_id, team_order, str(team_name)))

    for player_order, player_name in enumerate(
        _as_list(info.get("player_of_match"), "info.player_of_match"),
        start=1,
    ):
        rows["raw_match_player_of_match"].append((match_id, player_order, str(player_name)))

    players_by_team = _as_dict(info.get("players"), "info.players")
    for team_name, player_names in players_by_team.items():
        for player_order, player_name in enumerate(
            _as_list(player_names, f"info.players[{team_name!r}]"),
            start=1,
        ):
            rows["raw_match_players"].append(
                (match_id, str(team_name), player_order, str(player_name))
            )

    officials_by_role = _as_dict(info.get("officials"), "info.officials")
    for role, official_names in officials_by_role.items():
        for official_order, official_name in enumerate(
            _as_list(official_names, f"info.officials[{role!r}]"),
            start=1,
        ):
            rows["raw_match_officials"].append(
                (match_id, str(role), official_order, str(official_name))
            )

    registry = _as_dict(info.get("registry"), "info.registry")
    for registry_type in ("people", "venues"):
        registry_entries = _as_dict(registry.get(registry_type), f"info.registry.{registry_type}")
        for entity_name, registry_id in registry_entries.items():
            rows["raw_match_registry"].append(
                (match_id, registry_type, str(entity_name), str(registry_id))
            )

    event = _as_dict(info.get("event"), "info.event")
    if event:
        rows["raw_match_events"].append(
            (
                match_id,
                event.get("name"),
                _as_int(event.get("match_number")),
                str(event["group"]) if event.get("group") is not None else None,
                event.get("stage"),
                _json_text(event),
            )
        )

    outcome = _as_dict(info.get("outcome"), "info.outcome")
    if outcome:
        margin = _as_dict(outcome.get("by"), "info.outcome.by")
        rows["raw_match_outcomes"].append(
            (
                match_id,
                outcome.get("winner"),
                outcome.get("result"),
                outcome.get("bowl_out"),
                outcome.get("eliminator"),
                outcome.get("method"),
                _as_int(margin.get("innings")),
                _as_int(margin.get("runs")),
                _as_int(margin.get("wickets")),
                _json_text(outcome),
            )
        )

    toss = _as_dict(info.get("toss"), "info.toss")
    if toss:
        rows["raw_match_tosses"].append(
            (
                match_id,
                toss.get("winner"),
                toss.get("decision"),
                toss.get("uncontested"),
                _json_text(toss),
            )
        )

    for attempt_order, bowl_out in enumerate(
        _as_list(info.get("bowl_out"), "info.bowl_out"),
        start=1,
    ):
        bowl_out_item = _as_dict(bowl_out, "info.bowl_out[]")
        rows["raw_match_bowl_outs"].append(
            (
                match_id,
                attempt_order,
                bowl_out_item.get("bowler"),
                bowl_out_item.get("outcome"),
                _json_text(bowl_out_item),
            )
        )

    supersubs = _as_dict(info.get("supersubs"), "info.supersubs")
    for team_name, player_name in supersubs.items():
        rows["raw_match_supersubs"].append((match_id, str(team_name), str(player_name)))

    for missing_order, missing_item in enumerate(
        _as_list(info.get("missing"), "info.missing"),
        start=1,
    ):
        rows["raw_match_missing"].append(
            (match_id, missing_order, _json_text(missing_item))
        )

    # Innings, overs, deliveries, and every nested event are extracted separately.
    for innings_number, innings_item in enumerate(innings_list, start=1):
        innings_data = _as_dict(innings_item, f"innings[{innings_number}]")
        rows["raw_innings"].append(
            (
                match_id,
                innings_number,
                innings_data.get("team"),
                innings_data.get("declared"),
                innings_data.get("forfeited"),
                innings_data.get("super_over"),
                _json_text(innings_data),
            )
        )

        for player_order, player_name in enumerate(
            _as_list(innings_data.get("absent_hurt"), "innings.absent_hurt"),
            start=1,
        ):
            rows["raw_innings_absent_hurt"].append(
                (match_id, innings_number, player_order, str(player_name))
            )

        penalty_runs = _as_dict(
            innings_data.get("penalty_runs"),
            "innings.penalty_runs",
        )
        if penalty_runs:
            rows["raw_innings_penalty_runs"].append(
                (
                    match_id,
                    innings_number,
                    _as_int(penalty_runs.get("pre")),
                    _as_int(penalty_runs.get("post")),
                    _json_text(penalty_runs),
                )
            )

        target = _as_dict(innings_data.get("target"), "innings.target")
        if target:
            rows["raw_innings_targets"].append(
                (
                    match_id,
                    innings_number,
                    _as_float(target.get("overs")),
                    _as_int(target.get("runs")),
                    _json_text(target),
                )
            )

        for powerplay_order, powerplay in enumerate(
            _as_list(innings_data.get("powerplays"), "innings.powerplays"),
            start=1,
        ):
            powerplay_data = _as_dict(powerplay, "innings.powerplays[]")
            rows["raw_innings_powerplays"].append(
                (
                    match_id,
                    innings_number,
                    powerplay_order,
                    _as_float(powerplay_data.get("from")),
                    _as_float(powerplay_data.get("to")),
                    powerplay_data.get("type"),
                    _json_text(powerplay_data),
                )
            )

        miscounted_overs = _as_dict(
            innings_data.get("miscounted_overs"),
            "innings.miscounted_overs",
        )
        for over_identifier, miscount_details in miscounted_overs.items():
            miscount_data = _as_dict(
                miscount_details,
                f"innings.miscounted_overs[{over_identifier!r}]",
            )
            rows["raw_innings_miscounted_overs"].append(
                (
                    match_id,
                    innings_number,
                    str(over_identifier),
                    _as_float(miscount_data.get("balls")),
                    miscount_data.get("umpire"),
                    _json_text(miscount_data),
                )
            )

        for over_item in _as_list(innings_data.get("overs"), "innings.overs"):
            over_data = _as_dict(over_item, "innings.overs[]")
            over_number = _as_int(over_data.get("over"))
            if over_number is None:
                raise ValueError(
                    f"Match {match_id}, innings {innings_number}: "
                    "an over has no valid 'over' number."
                )
            rows["raw_overs"].append(
                (match_id, innings_number, over_number, _json_text(over_data))
            )

            for delivery_number, delivery_item in enumerate(
                _as_list(over_data.get("deliveries"), "over.deliveries"),
                start=1,
            ):
                delivery = _as_dict(delivery_item, "over.deliveries[]")
                runs = _as_dict(delivery.get("runs"), "delivery.runs")
                extras = _as_dict(delivery.get("extras"), "delivery.extras")
                rows["raw_deliveries"].append(
                    (
                        match_id,
                        innings_number,
                        over_number,
                        delivery_number,
                        (
                            str(delivery["actual_delivery"])
                            if delivery.get("actual_delivery") is not None
                            else None
                        ),
                        delivery.get("batter"),
                        delivery.get("bowler"),
                        delivery.get("non_striker"),
                        _as_int(runs.get("batter", runs.get("batsman"))),
                        _as_int(runs.get("extras")),
                        _as_int(runs.get("total")),
                        runs.get("non_boundary"),
                        _json_text(delivery),
                    )
                )

                for extra_type, extra_runs in extras.items():
                    rows["raw_delivery_extras"].append(
                        (
                            match_id,
                            innings_number,
                            over_number,
                            delivery_number,
                            str(extra_type),
                            _as_int(extra_runs),
                        )
                    )

                review = _as_dict(delivery.get("review"), "delivery.review")
                if review:
                    rows["raw_delivery_reviews"].append(
                        (
                            match_id,
                            innings_number,
                            over_number,
                            delivery_number,
                            review.get("by"),
                            review.get("umpire"),
                            review.get("batter"),
                            review.get("decision"),
                            review.get("umpires_call"),
                            _json_text(review),
                        )
                    )

                replacements = _as_dict(
                    delivery.get("replacements"),
                    "delivery.replacements",
                )
                for replacement_type in ("match", "role"):
                    for replacement_order, replacement_item in enumerate(
                        _as_list(
                            replacements.get(replacement_type),
                            f"delivery.replacements.{replacement_type}",
                        ),
                        start=1,
                    ):
                        replacement = _as_dict(
                            replacement_item,
                            f"delivery.replacements.{replacement_type}[]",
                        )
                        rows["raw_delivery_replacements"].append(
                            (
                                match_id,
                                innings_number,
                                over_number,
                                delivery_number,
                                replacement_type,
                                replacement_order,
                                replacement.get("in"),
                                replacement.get("out"),
                                replacement.get("reason"),
                                replacement.get("team"),
                                replacement.get("role"),
                                _json_text(replacement),
                            )
                        )

                for wicket_number, wicket_item in enumerate(
                    _as_list(delivery.get("wickets"), "delivery.wickets"),
                    start=1,
                ):
                    wicket = _as_dict(wicket_item, "delivery.wickets[]")
                    rows["raw_wickets"].append(
                        (
                            match_id,
                            innings_number,
                            over_number,
                            delivery_number,
                            wicket_number,
                            wicket.get("kind"),
                            wicket.get("player_out"),
                            _json_text(wicket),
                        )
                    )

                    for fielder_order, fielder_item in enumerate(
                        _as_list(wicket.get("fielders"), "wicket.fielders"),
                        start=1,
                    ):
                        if isinstance(fielder_item, dict):
                            fielder_name = fielder_item.get("name")
                        else:
                            fielder_name = str(fielder_item)
                        rows["raw_wicket_fielders"].append(
                            (
                                match_id,
                                innings_number,
                                over_number,
                                delivery_number,
                                wicket_number,
                                fielder_order,
                                fielder_name,
                                _json_text(fielder_item),
                            )
                        )

    return rows


def _insert_extracted_rows(
    connection: duckdb.DuckDBPyConnection,
    rows_by_table: dict[str, list[tuple[Any, ...]]],
) -> None:
    """Batch-write each raw section table for one match."""
    columns_by_table = {
        "raw_match_metadata": (
            "match_id", "data_version", "created", "revision", "meta_json"
        ),
        "raw_match_info": (
            "match_id", "balls_per_over", "city", "gender", "match_type",
            "match_type_number", "overs", "season", "team_type", "venue", "info_json"
        ),
        "raw_match_dates": ("match_id", "date_order", "match_date"),
        "raw_match_teams": ("match_id", "team_order", "team_name"),
        "raw_match_player_of_match": ("match_id", "player_order", "player_name"),
        "raw_match_players": ("match_id", "team_name", "player_order", "player_name"),
        "raw_match_officials": ("match_id", "official_role", "official_order", "official_name"),
        "raw_match_registry": ("match_id", "registry_type", "entity_name", "registry_id"),
        "raw_match_events": (
            "match_id", "event_name", "match_number", "event_group", "event_stage", "event_json"
        ),
        "raw_match_outcomes": (
            "match_id", "winner", "result", "bowl_out", "eliminator", "method",
            "margin_innings", "margin_runs", "margin_wickets", "outcome_json"
        ),
        "raw_match_tosses": ("match_id", "winner", "decision", "uncontested", "toss_json"),
        "raw_match_bowl_outs": ("match_id", "attempt_order", "bowler", "outcome", "bowl_out_json"),
        "raw_match_supersubs": ("match_id", "team_name", "player_name"),
        "raw_match_missing": ("match_id", "missing_order", "missing_json"),
        "raw_innings": (
            "match_id", "innings_number", "batting_team", "declared",
            "forfeited", "super_over", "innings_json"
        ),
        "raw_innings_absent_hurt": ("match_id", "innings_number", "player_order", "player_name"),
        "raw_innings_penalty_runs": (
            "match_id", "innings_number", "runs_pre", "runs_post", "penalty_runs_json"
        ),
        "raw_innings_targets": (
            "match_id", "innings_number", "target_overs", "target_runs", "target_json"
        ),
        "raw_innings_powerplays": (
            "match_id", "innings_number", "powerplay_order", "from_delivery",
            "to_delivery", "powerplay_type", "powerplay_json"
        ),
        "raw_innings_miscounted_overs": (
            "match_id", "innings_number", "over_identifier", "balls",
            "umpire", "miscounted_over_json"
        ),
        "raw_overs": ("match_id", "innings_number", "over_number", "over_json"),
        "raw_deliveries": (
            "match_id", "innings_number", "over_number", "delivery_number",
            "actual_delivery", "batter", "bowler", "non_striker", "batter_runs",
            "extras_runs", "total_runs", "non_boundary", "delivery_json"
        ),
        "raw_delivery_extras": (
            "match_id", "innings_number", "over_number", "delivery_number", "extra_type", "extra_runs"
        ),
        "raw_delivery_reviews": (
            "match_id", "innings_number", "over_number", "delivery_number",
            "requesting_team", "umpire", "batter", "decision", "umpires_call", "review_json"
        ),
        "raw_delivery_replacements": (
            "match_id", "innings_number", "over_number", "delivery_number",
            "replacement_type", "replacement_order", "player_in", "player_out",
            "reason", "team_name", "role_name", "replacement_json"
        ),
        "raw_wickets": (
            "match_id", "innings_number", "over_number", "delivery_number",
            "wicket_number", "dismissal_kind", "player_out", "wicket_json"
        ),
        "raw_wicket_fielders": (
            "match_id", "innings_number", "over_number", "delivery_number",
            "wicket_number", "fielder_order", "fielder_name", "fielder_json"
        ),
    }

    for table_name, columns in columns_by_table.items():
        _insert_rows(connection, table_name, columns, rows_by_table[table_name])


def _delete_match_extractions(
    connection: duckdb.DuckDBPyConnection,
    match_id: str,
) -> None:
    """Replace one match's extracted rows when its source revision changes."""
    for table_name in EXTRACTED_TABLES:
        connection.execute(f"DELETE FROM {table_name} WHERE match_id = ?", [match_id])


def _ensure_raw_schema(connection: duckdb.DuckDBPyConnection) -> None:
    """Create the raw document table, schema-version ledger, and all source tables."""
    for statement in TABLE_DDL:
        connection.execute(statement)


def _table_row_counts(connection: duckdb.DuckDBPyConnection) -> dict[str, int]:
    """Return row counts for every raw table so ingestion completeness is visible."""
    table_names = (
        RAW_MATCHES_TABLE,
        "raw_ingestion_state",
        *EXTRACTED_TABLES,
        *REGISTER_TABLES,
    )
    return {
        table_name: int(
            connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        )
        for table_name in table_names
    }


def load_raw_matches(
    data_root: Path | str = DEFAULT_DATA_ROOT,
    source_directory: Path | str | None = None,
) -> dict[str, Any]:
    """Load all Cricsheet IPL source fields into raw DuckDB without cleaning them.

    The full source JSON is retained in raw_matches.raw_json. The JSON's documented
    sections are also represented in raw_* tables for inspection and later notebook
    work. A schema-version ledger allows an existing JSON-only database to be
    backfilled once without downloading the archive again. Unchanged files are
    skipped; changed files have only their own extracted rows replaced.
    """
    root = Path(data_root)
    source_path = Path(source_directory) if source_directory else root / "ipl_json"
    database_path = root / RAW_DATABASE_NAME

    if not source_path.is_dir():
        legacy_source_path = root / "cricsheet" / "ipl_json"
        if legacy_source_path.is_dir():
            source_path = legacy_source_path
        else:
            raise FileNotFoundError(
                f"Cricsheet source directory not found: {source_path}. "
                "Run the downloader before loading raw matches."
            )

    json_files = sorted(source_path.rglob("*.json"))
    if not json_files:
        raise FileNotFoundError(f"No Cricsheet JSON files found under {source_path}.")

    root.mkdir(parents=True, exist_ok=True)
    inserted = 0
    updated = 0
    reprocessed = 0
    unchanged = 0
    connection = duckdb.connect(str(database_path))

    try:
        _ensure_raw_schema(connection)
        connection.execute("BEGIN TRANSACTION")

        for source_file in json_files:
            relative_name = source_file.relative_to(source_path).as_posix()
            match_id = source_file.stem
            source_hash = _sha256_file(source_file)

            existing = connection.execute(
                "SELECT source_sha256 FROM raw_matches WHERE source_file = ?",
                [relative_name],
            ).fetchone()
            state = connection.execute(
                """
                SELECT source_sha256, schema_version
                FROM raw_ingestion_state
                WHERE source_file = ?
                """,
                [relative_name],
            ).fetchone()

            # Only skip a file if both its content and its extracted-table schema
            # are current. Older JSON-only databases are automatically backfilled.
            if (
                existing
                and existing[0] == source_hash
                and state
                and state[0] == source_hash
                and state[1] == RAW_SCHEMA_VERSION
            ):
                unchanged += 1
                continue

            raw_text = source_file.read_text(encoding="utf-8")
            payload = json.loads(raw_text)
            if not isinstance(payload, dict):
                raise ValueError(f"Expected a JSON object in {source_file}.")
            if not isinstance(payload.get("info"), dict) or not isinstance(payload.get("innings"), list):
                raise ValueError(
                    f"Match {match_id} does not contain the expected Cricsheet info and innings sections."
                )

            extracted_rows = _extract_match_rows(match_id, payload)
            loaded_at = datetime.now(timezone.utc)

            if existing:
                _delete_match_extractions(connection, match_id)

            # Keep the exact source document in addition to the extracted raw tables.
            connection.execute(
                """
                INSERT INTO raw_matches
                    (source_file, match_id, raw_json, source_sha256, loaded_at_utc)
                VALUES (?, ?, ?::JSON, ?, ?)
                ON CONFLICT (source_file) DO UPDATE SET
                    match_id = excluded.match_id,
                    raw_json = excluded.raw_json,
                    source_sha256 = excluded.source_sha256,
                    loaded_at_utc = excluded.loaded_at_utc
                """,
                [relative_name, match_id, raw_text, source_hash, loaded_at],
            )
            _insert_extracted_rows(connection, extracted_rows)

            connection.execute(
                """
                INSERT INTO raw_ingestion_state
                    (source_file, match_id, source_sha256, schema_version, extracted_at_utc)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (source_file) DO UPDATE SET
                    match_id = excluded.match_id,
                    source_sha256 = excluded.source_sha256,
                    schema_version = excluded.schema_version,
                    extracted_at_utc = excluded.extracted_at_utc
                """,
                [relative_name, match_id, source_hash, RAW_SCHEMA_VERSION, loaded_at],
            )

            if not existing:
                inserted += 1
            elif existing[0] != source_hash:
                updated += 1
            else:
                reprocessed += 1

        connection.execute("COMMIT")
        table_counts = _table_row_counts(connection)
    except Exception:
        connection.execute("ROLLBACK")
        raise
    finally:
        connection.close()

    return {
        "database": str(database_path),
        "source_directory": str(source_path),
        "source_json_files": len(json_files),
        "inserted": inserted,
        "updated": updated,
        "reprocessed_for_schema": reprocessed,
        "unchanged": unchanged,
        "total_rows": table_counts[RAW_MATCHES_TABLE],
        "raw_table_count": len(table_counts),
        "table_counts": table_counts,
    }


def load_cricsheet_registers(
    data_root: Path | str = DEFAULT_DATA_ROOT,
) -> dict[str, Any]:
    """Load all four Cricsheet people and venue Register CSVs into raw DuckDB.

    The full CSV row is retained as JSON, while common identifiers and external
    keys are exposed for joins. The entire Register is included because it is
    Cricsheet's reference source for players, officials, and venues across matches.
    """
    root = Path(data_root)
    register_directory = root / "register"
    database_path = root / RAW_DATABASE_NAME
    register_files = (
        "people.csv",
        "names.csv",
        "venues.csv",
        "venue_names.csv",
    )
    required_columns = {
        "people.csv": {"identifier", "name", "unique_name"},
        "names.csv": {"identifier", "name"},
        "venues.csv": {"identifier", "name", "unique_name"},
        "venue_names.csv": {"identifier", "name"},
    }
    table_by_file = {
        "people.csv": "raw_cricsheet_people_registry",
        "names.csv": "raw_cricsheet_person_name_variants",
        "venues.csv": "raw_cricsheet_venue_registry",
        "venue_names.csv": "raw_cricsheet_venue_name_variants",
    }
    source_urls = {
        "people.csv": "https://cricsheet.org/register/people.csv",
        "names.csv": "https://cricsheet.org/register/names.csv",
        "venues.csv": "https://cricsheet.org/register/venues.csv",
        "venue_names.csv": "https://cricsheet.org/register/venue_names.csv",
    }

    missing_files = [
        filename
        for filename in register_files
        if not (register_directory / filename).is_file()
    ]
    if missing_files:
        raise FileNotFoundError(
            "Cricsheet Register files are missing: "
            f"{missing_files}. Run the ingestion entry point to download them."
        )

    loaded = 0
    updated = 0
    unchanged = 0
    connection = duckdb.connect(str(database_path))
    try:
        _ensure_raw_schema(connection)
        connection.execute("BEGIN TRANSACTION")

        for filename in register_files:
            csv_path = register_directory / filename
            source_hash = _sha256_file(csv_path)
            state = connection.execute(
                """
                SELECT source_sha256, schema_version
                FROM raw_register_state
                WHERE source_file = ?
                """,
                [filename],
            ).fetchone()

            if (
                state
                and state[0] == source_hash
                and state[1] == REGISTER_SCHEMA_VERSION
            ):
                unchanged += 1
                continue

            with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                headers = set(reader.fieldnames or [])
                missing_columns = required_columns[filename] - headers
                if missing_columns:
                    raise ValueError(
                        f"{filename} is missing required columns: "
                        f"{sorted(missing_columns)}"
                    )
                source_rows = [dict(row) for row in reader]

            table_name = table_by_file[filename]
            connection.execute(f"DELETE FROM {table_name}")

            if filename == "people.csv":
                rows = []
                for source_row in source_rows:
                    external_ids = {
                        key: value
                        for key, value in source_row.items()
                        if key.startswith("key_") and value
                    }
                    rows.append(
                        (
                            source_row.get("identifier"),
                            source_row.get("name"),
                            source_row.get("unique_name"),
                            _json_text(external_ids),
                            _json_text(source_row),
                        )
                    )
                if rows:
                    connection.executemany(
                        f"""
                        INSERT INTO {table_name}
                            (identifier, name, unique_name, external_ids_json, raw_row_json)
                        VALUES (?, ?, ?::JSON, ?::JSON, ?::JSON)
                        """,
                        rows,
                    )

            elif filename == "venues.csv":
                rows = []
                for source_row in source_rows:
                    external_ids = {
                        key: value
                        for key, value in source_row.items()
                        if key.startswith("key_") and value
                    }
                    rows.append(
                        (
                            source_row.get("identifier"),
                            source_row.get("name"),
                            source_row.get("unique_name"),
                            _json_text(external_ids),
                            _json_text(source_row),
                        )
                    )
                if rows:
                    connection.executemany(
                        f"""
                        INSERT INTO {table_name}
                            (identifier, name, unique_name, external_ids_json, raw_row_json)
                        VALUES (?, ?, ?, ?::JSON, ?::JSON)
                        """,
                        rows,
                    )

            else:
                rows = [
                    (
                        source_row.get("identifier"),
                        source_row.get("name"),
                        _json_text(source_row),
                    )
                    for source_row in source_rows
                ]
                if rows:
                    connection.executemany(
                        f"""
                        INSERT INTO {table_name}
                            (identifier, name, raw_row_json)
                        VALUES (?, ?, ?::JSON)
                        """,
                        rows,
                    )

            connection.execute(
                """
                INSERT INTO raw_register_state
                    (
                        source_file,
                        source_url,
                        source_sha256,
                        schema_version,
                        source_row_count,
                        extracted_at_utc
                    )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (source_file) DO UPDATE SET
                    source_url = excluded.source_url,
                    source_sha256 = excluded.source_sha256,
                    schema_version = excluded.schema_version,
                    source_row_count = excluded.source_row_count,
                    extracted_at_utc = excluded.extracted_at_utc
                """,
                [
                    filename,
                    source_urls[filename],
                    source_hash,
                    REGISTER_SCHEMA_VERSION,
                    len(source_rows),
                    datetime.now(timezone.utc),
                ],
            )

            if state:
                updated += 1
            else:
                loaded += 1

        connection.execute("COMMIT")
        register_table_counts = {
            table_name: int(
                connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            )
            for table_name in REGISTER_TABLES
        }
    except Exception:
        connection.execute("ROLLBACK")
        raise
    finally:
        connection.close()

    return {
        "register_files": len(register_files),
        "loaded": loaded,
        "updated": updated,
        "unchanged": unchanged,
        "table_counts": register_table_counts,
    }


def main() -> None:
    """Download or reuse the local Cricsheet archive, then populate raw DuckDB."""
    parser = argparse.ArgumentParser(
        description=(
            "Preserve every Cricsheet IPL JSON document and expose its source "
            "sections as raw DuckDB tables."
        )
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=DEFAULT_DATA_ROOT,
        help="Raw data directory (default: data/raw).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Download a fresh Cricsheet archive before loading it.",
    )
    args = parser.parse_args()

    # Reuse the legacy nested download location when it is the only existing cache.
    # This avoids downloading the same archive again after the folder layout changed.
    legacy_root = args.data_root / "cricsheet"
    download_root = args.data_root
    if (
        not (args.data_root / "ipl_json").is_dir()
        and not (args.data_root / "ipl_json.zip").is_file()
        and (legacy_root / "ipl_json").is_dir()
    ):
        download_root = legacy_root

    download_result = download_ipl_archive(
        data_root=download_root,
        force=args.force,
    )
    register_download_result = download_register_data(
        data_root=args.data_root,
        force=args.force,
    )
    database_result = load_raw_matches(
        data_root=args.data_root,
        source_directory=download_root / "ipl_json",
    )
    register_database_result = load_cricsheet_registers(data_root=args.data_root)
    database_result["register"] = register_database_result
    database_result["table_counts"].update(register_database_result["table_counts"])
    database_result["raw_table_count"] = len(database_result["table_counts"])

    print(
        json.dumps(
            {
                "download": download_result,
                "register_download": register_download_result,
                "database": database_result,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
