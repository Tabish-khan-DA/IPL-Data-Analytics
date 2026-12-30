"""Build the curated IPL DuckDB from the preserved raw Cricsheet DuckDB.

This module does not run automatically. Import it and call build_curated_database()
from the user's notebook. The raw database is opened read-only.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import duckdb

from pipelines.transformation.team_identity import canonical_team_name


DDL = """
CREATE TABLE IF NOT EXISTS dim_team (
    team_key BIGINT PRIMARY KEY,
    team_name VARCHAR NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dim_venue (
    venue_key BIGINT PRIMARY KEY,
    cricsheet_venue_id VARCHAR UNIQUE,
    venue_name VARCHAR NOT NULL,
    city VARCHAR
);

CREATE TABLE IF NOT EXISTS dim_person (
    person_key BIGINT PRIMARY KEY,
    cricsheet_person_id VARCHAR UNIQUE,
    display_name VARCHAR NOT NULL,
    unique_name VARCHAR,
    identity_status VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_match (
    match_key BIGINT PRIMARY KEY,
    match_id VARCHAR NOT NULL UNIQUE,
    source_file VARCHAR,
    match_date DATE,
    season VARCHAR,
    city VARCHAR,
    venue_key BIGINT,
    match_type VARCHAR,
    gender VARCHAR,
    scheduled_overs INTEGER,
    balls_per_over INTEGER,
    toss_winner_team_key BIGINT,
    toss_decision VARCHAR,
    winner_team_key BIGINT,
    outcome_result VARCHAR,
    outcome_method VARCHAR,
    win_margin_runs INTEGER,
    win_margin_wickets INTEGER,
    event_name VARCHAR,
    event_match_number INTEGER,
    event_stage VARCHAR,
    player_of_match_json JSON,
    source_sha256 VARCHAR,
    eliminator_team_key BIGINT
);

CREATE TABLE IF NOT EXISTS bridge_match_team (
    match_key BIGINT NOT NULL,
    team_key BIGINT NOT NULL,
    team_order INTEGER NOT NULL,
    PRIMARY KEY (match_key, team_key)
);

CREATE TABLE IF NOT EXISTS bridge_match_person_role (
    match_key BIGINT NOT NULL,
    person_key BIGINT NOT NULL,
    team_key BIGINT,
    role VARCHAR NOT NULL,
    role_detail VARCHAR,
    person_order INTEGER,
    PRIMARY KEY (match_key, person_key, role, role_detail)
);

CREATE TABLE IF NOT EXISTS fact_innings (
    match_key BIGINT NOT NULL,
    innings_number INTEGER NOT NULL,
    batting_team_key BIGINT,
    total_runs BIGINT NOT NULL,
    batter_runs BIGINT NOT NULL,
    extras_runs BIGINT NOT NULL,
    penalty_runs BIGINT NOT NULL,
    wickets BIGINT NOT NULL,
    legal_balls BIGINT NOT NULL,
    declared BOOLEAN,
    forfeited BOOLEAN,
    super_over BOOLEAN,
    target_runs INTEGER,
    target_overs DOUBLE,
    PRIMARY KEY (match_key, innings_number)
);

CREATE TABLE IF NOT EXISTS fact_delivery (
    match_key BIGINT NOT NULL,
    innings_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL,
    delivery_number INTEGER NOT NULL,
    batter_person_key BIGINT,
    bowler_person_key BIGINT,
    non_striker_person_key BIGINT,
    batter_runs INTEGER NOT NULL,
    wides INTEGER NOT NULL,
    no_balls INTEGER NOT NULL,
    byes INTEGER NOT NULL,
    leg_byes INTEGER NOT NULL,
    penalty_runs INTEGER NOT NULL,
    total_runs INTEGER NOT NULL,
    non_boundary BOOLEAN,
    legal_ball BOOLEAN NOT NULL,
    delivery_json JSON,
    PRIMARY KEY (match_key, innings_number, over_number, delivery_number)
);

CREATE TABLE IF NOT EXISTS fact_wicket (
    match_key BIGINT NOT NULL,
    innings_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL,
    delivery_number INTEGER NOT NULL,
    wicket_number INTEGER NOT NULL,
    dismissed_person_key BIGINT,
    dismissal_kind VARCHAR,
    fielders_json JSON,
    wicket_json JSON,
    PRIMARY KEY (match_key, innings_number, over_number, delivery_number, wicket_number)
);

CREATE TABLE IF NOT EXISTS source_match (
    match_id VARCHAR PRIMARY KEY,
    source_file VARCHAR,
    source_sha256 VARCHAR,
    loaded_at_utc TIMESTAMP WITH TIME ZONE,
    raw_json JSON NOT NULL
);
"""


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value) if value is not None else default
    except (TypeError, ValueError, OverflowError):
        return default


def _json_text(value: Any) -> str | None:
    return None if value is None else json.dumps(value, ensure_ascii=False)


def _date(value: Any):
    if isinstance(value, list):
        value = value[0] if value else None
    return value or None


def migrate_event_stage(curated_database_path: str | Path) -> dict[str, int]:
    """Add Cricsheet event stage to an existing curated database without rebuilding it.

    The migration only adds/updates dim_match.event_stage. All other tables,
    rows, and columns remain untouched. It is safe to run more than once.
    """
    curated_path = Path(curated_database_path).expanduser().resolve()
    if not curated_path.is_file():
        raise FileNotFoundError(f"Curated DuckDB not found: {curated_path}")

    connection = duckdb.connect(str(curated_path))
    try:
        tables = {
            row[0] for row in connection.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        }
        missing = {"dim_match", "source_match"} - tables
        if missing:
            raise RuntimeError(
                f"Curated database is missing required tables: {sorted(missing)}"
            )

        connection.execute("BEGIN TRANSACTION")
        # IF NOT EXISTS makes this safe for databases that already have the column.
        connection.execute(
            "ALTER TABLE dim_match ADD COLUMN IF NOT EXISTS event_stage VARCHAR"
        )
        # source_match.raw_json is the preserved Cricsheet document. Match on the
        # stable match_id; do not infer stages from dates or match numbers.
        connection.execute("""
            UPDATE dim_match AS match
            SET event_stage = json_extract_string(source.raw_json, '$.info.event.stage')
            FROM source_match AS source
            WHERE match.match_id = source.match_id
              AND match.event_stage IS DISTINCT FROM
                  json_extract_string(source.raw_json, '$.info.event.stage')
        """)

        result = connection.execute("""
            SELECT
                COUNT(*) AS total_matches,
                COUNT(event_stage) AS matches_with_stage
            FROM dim_match
        """).fetchone()
        connection.execute("COMMIT")
        return {
            "total_matches": int(result[0]),
            "matches_with_stage": int(result[1]),
            "matches_without_stage": int(result[0] - result[1]),
        }
    except Exception:
        try:
            connection.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        connection.close()



def migrate_super_over_outcomes(curated_database_path: str | Path) -> dict[str, int]:
    """Add Cricsheet's recorded super-over winner to an existing curated database.

    This targeted, repeatable migration only adds/updates dim_match.eliminator_team_key.
    It reads the preserved source_match.raw_json and resolves the source team name
    through the project's canonical team identity mapping; it never rebuilds core
    curated tables or touches the raw database.
    """
    curated_path = Path(curated_database_path).expanduser().resolve()
    if not curated_path.is_file():
        raise FileNotFoundError(f"Curated DuckDB not found: {curated_path}")

    connection = duckdb.connect(str(curated_path))
    try:
        available = {
            row[0] for row in connection.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        }
        missing = {"dim_match", "dim_team", "source_match"} - available
        if missing:
            raise RuntimeError(
                f"Curated database is missing required tables: {sorted(missing)}"
            )

        connection.execute("BEGIN TRANSACTION")
        connection.execute(
            "ALTER TABLE dim_match ADD COLUMN IF NOT EXISTS eliminator_team_key BIGINT"
        )
        team_keys = {
            str(name): int(key)
            for key, name in connection.execute(
                "SELECT team_key, team_name FROM dim_team"
            ).fetchall()
        }
        source_rows = connection.execute(
            "SELECT match_id, raw_json FROM source_match"
        ).fetchall()

        updates = []
        unresolved = 0
        matches_with_eliminator = 0
        for match_id, raw_json in source_rows:
            payload = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
            outcome = _as_dict(_as_dict(payload).get("info", {}).get("outcome"))
            source_winner = outcome.get("eliminator")
            team_key = None
            if source_winner:
                matches_with_eliminator += 1
                canonical_name = canonical_team_name(str(source_winner))
                team_key = team_keys.get(canonical_name)
                if team_key is None:
                    unresolved += 1
            updates.append((team_key, str(match_id)))

        connection.executemany(
            "UPDATE dim_match SET eliminator_team_key = ? WHERE match_id = ?",
            updates,
        )
        if unresolved:
            raise RuntimeError(
                f"Could not resolve {unresolved} Cricsheet eliminator team name(s) "
                "against dim_team; transaction rolled back."
            )
        connection.execute("COMMIT")
        return {
            "matches_read": len(source_rows),
            "matches_with_eliminator": matches_with_eliminator,
            "matches_without_eliminator": len(source_rows) - matches_with_eliminator,
            "unresolved_eliminators": unresolved,
        }
    except Exception:
        try:
            connection.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        connection.close()


def build_curated_database(
    raw_database_path: str | Path,
    curated_database_path: str | Path,
    *,
    replace_existing: bool = False,
) -> dict[str, Any]:
    """Create and populate curated tables from every row in raw_matches.

    By default, refuses to overwrite an existing curated database. Set
    replace_existing=True only when you intentionally want a full rebuild.
    All curated writes happen in one transaction. The raw database is read-only.
    """
    raw_path = Path(raw_database_path).expanduser().resolve()
    curated_path = Path(curated_database_path).expanduser().resolve()

    if not raw_path.is_file():
        raise FileNotFoundError(f"Raw DuckDB not found: {raw_path}")
    if curated_path.exists() and not replace_existing:
        raise FileExistsError(
            f"Curated database already exists: {curated_path}. "
            "To rebuild it intentionally, pass replace_existing=True."
        )

    curated_path.parent.mkdir(parents=True, exist_ok=True)
    raw = duckdb.connect(str(raw_path), read_only=True)
    out = duckdb.connect(str(curated_path))

    try:
        required = {
            "raw_matches", "raw_cricsheet_people_registry",
            "raw_cricsheet_person_name_variants",
            "raw_cricsheet_venue_registry",
            "raw_match_registry",
        }
        present = {
            row[0] for row in raw.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema='main'"
            ).fetchall()
        }
        missing = sorted(required - present)
        if missing:
            raise RuntimeError(f"Raw database is missing required tables: {missing}")

        raw_matches = raw.execute("""
            SELECT source_file, match_id, raw_json, source_sha256, loaded_at_utc
            FROM raw_matches
            ORDER BY match_id
        """).fetchall()
        if not raw_matches:
            raise RuntimeError("raw_matches contains no records.")

        # Read register tables once. Per-match registry IDs take precedence
        # over name-variant resolution.
        people_register = raw.execute("""
            SELECT identifier, name, unique_name
            FROM raw_cricsheet_people_registry
        """).fetchall()
        people_variants = raw.execute("""
            SELECT identifier, name FROM raw_cricsheet_person_name_variants
        """).fetchall()
        venue_register = raw.execute("""
            SELECT identifier, name FROM raw_cricsheet_venue_registry
        """).fetchall()

        canonical_person = {
            str(pid): (name, unique_name)
            for pid, name, unique_name in people_register
        }
        variant_ids: dict[str, set[str]] = defaultdict(set)
        for pid, name in people_variants:
            if pid is not None and name:
                variant_ids[str(name)].add(str(pid))
        for pid, (name, _unique) in canonical_person.items():
            if name:
                variant_ids[str(name)].add(pid)

        canonical_venue = {
            str(vid): str(name)
            for vid, name in venue_register if vid is not None and name
        }

        # Gather source records and stable entity identifiers before assigning keys.
        parsed = []
        team_names: set[str] = set()
        venue_ids: dict[str, str] = {}
        venue_names: set[str] = set()
        person_names_by_id: dict[str, set[str]] = defaultdict(set)
        unresolved_people: set[str] = set()

        for source_file, match_id, raw_json, sha, loaded_at in raw_matches:
            payload = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
            info = _as_dict(payload.get("info"))
            mid = str(match_id)
            teams = [canonical_team_name(str(x)) for x in _as_list(info.get("teams")) if x]
            team_names.update(teams)
            venue_name = info.get("venue")
            venue_registry = _as_dict(_as_dict(info.get("registry")).get("venues"))
            venue_id = venue_registry.get(venue_name) if venue_name else None
            if venue_name:
                venue_names.add(str(venue_name))
                if venue_id:
                    venue_ids[str(venue_id)] = str(venue_name)

            registry_people = _as_dict(_as_dict(info.get("registry")).get("people"))

            def person_token(name: Any, role: str) -> str | None:
                if not name:
                    return None
                display = str(name)
                pid = registry_people.get(display)
                if pid:
                    token = str(pid)
                    person_names_by_id[token].add(display)
                    return token
                candidates = variant_ids.get(display, set())
                if len(candidates) == 1:
                    token = next(iter(candidates))
                    person_names_by_id[token].add(display)
                    return token
                # Never merge unresolved people by name alone.
                token = f"UNRESOLVED:{mid}:{role}:{display}"
                unresolved_people.add(token)
                person_names_by_id[token].add(display)
                return token

            parsed.append({
                "source_file": source_file, "match_id": mid, "payload": payload,
                "info": info, "sha": sha, "loaded_at": loaded_at,
                "teams": teams, "venue_name": str(venue_name) if venue_name else None,
                "venue_id": str(venue_id) if venue_id else None,
                "registry_people": registry_people,
                "person_token": person_token,
            })

            # Gather all people that can appear in match-level roles and deliveries.
            for team, names in _as_dict(info.get("players")).items():
                team_names.add(canonical_team_name(str(team)))
                for name in _as_list(names):
                    person_token(name, "player")
            for role, names in _as_dict(info.get("officials")).items():
                for name in _as_list(names):
                    person_token(name, f"official:{role}")
            for name in _as_list(info.get("player_of_match")):
                person_token(name, "player_of_match")
            for inning_no, inning in enumerate(_as_list(payload.get("innings")), start=1):
                for over in _as_list(_as_dict(inning).get("overs")):
                    for delivery in _as_list(_as_dict(over).get("deliveries")):
                        for field in ("batter", "bowler", "non_striker"):
                            person_token(_as_dict(delivery).get(field), field)
                    for delivery in _as_list(_as_dict(over).get("deliveries")):
                        for wicket in _as_list(_as_dict(delivery).get("wickets")):
                            person_token(_as_dict(wicket).get("player_out"), "dismissed")
                            for fielder in _as_list(_as_dict(wicket).get("fielders")):
                                person_token(_as_dict(fielder).get("name"), "fielder")

        team_key = {name: i for i, name in enumerate(sorted(team_names), start=1)}
        venue_tokens = sorted(set(venue_ids) | {f"NAME:{n}" for n in venue_names})
        venue_key = {token: i for i, token in enumerate(venue_tokens, start=1)}
        all_person_tokens = sorted(person_names_by_id)
        person_key = {token: i for i, token in enumerate(all_person_tokens, start=1)}
        match_key = {
            row["match_id"]: i for i, row in enumerate(parsed, start=1)
        }

        # Create or rebuild all curated objects in one transaction.
        out.execute("BEGIN TRANSACTION")
        for statement in DDL.strip().split(";"):
            if statement.strip():
                out.execute(statement)
        if replace_existing:
            for table in (
                "fact_wicket", "fact_delivery", "fact_innings",
                "bridge_match_person_role", "bridge_match_team",
                "dim_match", "dim_person", "dim_venue", "dim_team",
                "source_match",
            ):
                out.execute(f"DELETE FROM {table}")

        out.executemany(
            "INSERT INTO dim_team VALUES (?, ?)",
            [(key, name) for name, key in team_key.items()],
        )

        venue_rows = []
        for token, key in venue_key.items():
            if token.startswith("NAME:"):
                name, vid = token[5:], None
            else:
                vid, name = token, canonical_venue.get(token) or venue_ids.get(token)
            venue_rows.append((key, vid, name, None))
        out.executemany(
            "INSERT INTO dim_venue VALUES (?, ?, ?, ?)", venue_rows
        )

        person_rows = []
        for token, key in person_key.items():
            names = sorted(person_names_by_id.get(token, set()))
            is_unresolved = token.startswith("UNRESOLVED:")
            reg = canonical_person.get(token)
            display = (reg[0] if reg and reg[0] else None) or (names[0] if names else token)
            unique = reg[1] if reg else None
            person_rows.append((
                key, None if is_unresolved else token, display, unique,
                "unresolved_match_scoped" if is_unresolved else "cricsheet_id",
            ))
        out.executemany(
            "INSERT INTO dim_person VALUES (?, ?, ?, ?, ?)", person_rows
        )

        # Resolve person names using the exact same safe rule used during key collection.
        def resolve_person(record: dict, name: Any, role: str):
            if not name:
                return None
            text_name = str(name)
            pid = record["registry_people"].get(text_name)
            if pid:
                token = str(pid)
            else:
                candidates = variant_ids.get(text_name, set())
                token = next(iter(candidates)) if len(candidates) == 1 else (
                    f"UNRESOLVED:{record['match_id']}:{role}:{text_name}"
                )
            return person_key[token]

        dim_match_rows = []
        source_rows = []
        match_team_rows = []
        role_rows = []
        innings_rows = []
        delivery_rows = []
        wicket_rows = []

        for record in parsed:
            info = record["info"]
            mid = record["match_id"]
            mk = match_key[mid]
            teams = record["teams"]
            venue_token = record["venue_id"] or (
                f"NAME:{record['venue_name']}" if record["venue_name"] else None
            )
            vk = venue_key.get(venue_token)
            toss = _as_dict(info.get("toss"))
            outcome = _as_dict(info.get("outcome"))
            margin = _as_dict(outcome.get("by"))
            event = _as_dict(info.get("event"))
            pom = _as_list(info.get("player_of_match"))
            winner_key = team_key.get(canonical_team_name(outcome["winner"])) if outcome.get("winner") else None
            # Cricsheet records a super-over winner separately as outcome.eliminator.
            # Resolve it through the same canonical team identity mapping as match winners.
            eliminator_key = (
                team_key.get(canonical_team_name(outcome["eliminator"]))
                if outcome.get("eliminator") else None
            )
            toss_winner_key = team_key.get(canonical_team_name(toss["winner"])) if toss.get("winner") else None
            dim_match_rows.append((
                mk, mid, record["source_file"], _date(info.get("dates")),
                str(info.get("season")) if info.get("season") is not None else None,
                info.get("city"), vk, info.get("match_type"), info.get("gender"),
                _int(info.get("overs")) if info.get("overs") is not None else None,
                _int(info.get("balls_per_over"), 6), toss_winner_key,
                toss.get("decision"), winner_key, outcome.get("result"),
                outcome.get("method"), margin.get("runs"), margin.get("wickets"),
                event.get("name"), event.get("match_number"), event.get("stage"),
                _json_text(pom), record["sha"], eliminator_key,
            ))
            source_rows.append((
                mid, record["source_file"], record["sha"], record["loaded_at"],
                _json_text(record["payload"]),
            ))

            for order, team in enumerate(teams, start=1):
                match_team_rows.append((mk, team_key[team], order))

            for team, names in _as_dict(info.get("players")).items():
                for order, name in enumerate(_as_list(names), start=1):
                    pk = resolve_person(record, name, "player")
                    role_rows.append((mk, pk, team_key.get(canonical_team_name(str(team))), "player", "playing_xi", order))
            for role, names in _as_dict(info.get("officials")).items():
                for order, name in enumerate(_as_list(names), start=1):
                    pk = resolve_person(record, name, f"official:{role}")
                    role_rows.append((mk, pk, None, "official", str(role), order))
            for order, name in enumerate(pom, start=1):
                pk = resolve_person(record, name, "player_of_match")
                role_rows.append((mk, pk, None, "award", "player_of_match", order))

            for innings_number, inning_value in enumerate(_as_list(record["payload"].get("innings")), start=1):
                inning = _as_dict(inning_value)
                batting_team = inning.get("team")
                batting_team_key = team_key.get(canonical_team_name(batting_team)) if batting_team else None
                deliveries = []
                total_runs = batter_runs = extras_runs = legal_balls = 0
                for over in _as_list(inning.get("overs")):
                    over_number = _int(_as_dict(over).get("over"))
                    for delivery_number, delivery_value in enumerate(
                        _as_list(_as_dict(over).get("deliveries")), start=1
                    ):
                        delivery = _as_dict(delivery_value)
                        runs = _as_dict(delivery.get("runs"))
                        extras = _as_dict(delivery.get("extras"))
                        br = _int(runs.get("batter", runs.get("batsman")))
                        tr = _int(runs.get("total"))
                        wides = _int(extras.get("wides"))
                        no_balls = _int(extras.get("noballs"))
                        byes = _int(extras.get("byes"))
                        leg_byes = _int(extras.get("legbyes"))
                        penalty = _int(extras.get("penalty"))
                        legal = wides == 0 and no_balls == 0
                        total_runs += tr
                        batter_runs += br
                        extras_runs += _int(runs.get("extras"))
                        legal_balls += int(legal)
                        deliveries.append((
                            mk, innings_number, over_number, delivery_number,
                            resolve_person(record, delivery.get("batter"), "batter"),
                            resolve_person(record, delivery.get("bowler"), "bowler"),
                            resolve_person(record, delivery.get("non_striker"), "non_striker"),
                            br, wides, no_balls, byes, leg_byes, penalty, tr,
                            delivery.get("non_boundary"), legal, _json_text(delivery),
                        ))
                        for wicket_number, wicket_value in enumerate(
                            _as_list(delivery.get("wickets")), start=1
                        ):
                            wicket = _as_dict(wicket_value)
                            fielders = _as_list(wicket.get("fielders"))
                            wicket_rows.append((
                                mk, innings_number, over_number, delivery_number,
                                wicket_number,
                                resolve_person(record, wicket.get("player_out"), "dismissed"),
                                wicket.get("kind"), _json_text(fielders),
                                _json_text(wicket),
                            ))

                penalty_info = _as_dict(inning.get("penalty_runs"))
                penalty_total = _int(penalty_info.get("pre")) + _int(penalty_info.get("post"))
                target = _as_dict(inning.get("target"))
                wicket_count = sum(
                    len(_as_list(_as_dict(d).get("wickets")))
                    for over in _as_list(inning.get("overs"))
                    for d in _as_list(_as_dict(over).get("deliveries"))
                )
                innings_rows.append((
                    mk, innings_number, batting_team_key,
                    total_runs + penalty_total, batter_runs, extras_runs,
                    penalty_total, wicket_count, legal_balls,
                    inning.get("declared"), inning.get("forfeited"),
                    inning.get("super_over"), target.get("runs"), target.get("overs"),
                ))
                delivery_rows.extend(deliveries)

        out.executemany(
            "INSERT INTO dim_match VALUES (" + ", ".join(["?"] * 24) + ")",
            dim_match_rows,
        )
        out.executemany(
            "INSERT INTO source_match VALUES (?, ?, ?, ?, ?)", source_rows
        )
        out.executemany(
            "INSERT INTO bridge_match_team VALUES (?, ?, ?)", match_team_rows
        )
        out.executemany(
            "INSERT INTO bridge_match_person_role VALUES (?, ?, ?, ?, ?, ?)",
            role_rows,
        )
        out.executemany(
            "INSERT INTO fact_innings VALUES (" + ", ".join(["?"] * 14) + ")",
            innings_rows,
        )
        out.executemany(
            "INSERT INTO fact_delivery VALUES (" + ", ".join(["?"] * 17) + ")",
            delivery_rows,
        )
        out.executemany(
            "INSERT INTO fact_wicket VALUES (" + ", ".join(["?"] * 9) + ")",
            wicket_rows,
        )
        # Starter analytical views. These are derived from the curated facts,
        # so the applications do not need to repeat basic joins.
        out.execute("""
            CREATE OR REPLACE VIEW vw_match_overview AS
            SELECT
                m.match_id,
                m.match_date,
                m.season,
                m.city,
                v.venue_name,
                m.match_type,
                string_agg(t.team_name, ' vs ' ORDER BY bmt.team_order) AS teams,
                toss.team_name AS toss_winner,
                m.toss_decision,
                winner.team_name AS winner,
                m.outcome_result,
                m.outcome_method,
                m.win_margin_runs,
                m.win_margin_wickets
            FROM dim_match m
            LEFT JOIN dim_venue v ON v.venue_key = m.venue_key
            LEFT JOIN bridge_match_team bmt ON bmt.match_key = m.match_key
            LEFT JOIN dim_team t ON t.team_key = bmt.team_key
            LEFT JOIN dim_team toss ON toss.team_key = m.toss_winner_team_key
            LEFT JOIN dim_team winner ON winner.team_key = m.winner_team_key
            GROUP BY ALL
        """)
        out.execute("""
            CREATE OR REPLACE VIEW vw_innings_scorecard AS
            SELECT
                m.match_id,
                m.match_date,
                i.innings_number,
                t.team_name AS batting_team,
                i.total_runs,
                i.wickets,
                i.legal_balls,
                i.batter_runs,
                i.extras_runs,
                i.penalty_runs,
                i.super_over,
                i.target_runs,
                i.target_overs
            FROM fact_innings i
            JOIN dim_match m ON m.match_key = i.match_key
            LEFT JOIN dim_team t ON t.team_key = i.batting_team_key
        """)

        out.execute("COMMIT")

        counts = {}
        for table in (
            "dim_match", "dim_team", "dim_person", "dim_venue",
            "bridge_match_team", "bridge_match_person_role",
            "fact_innings", "fact_delivery", "fact_wicket", "source_match",
        ):
            counts[table] = out.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

        return {
            "raw_matches_read": len(raw_matches),
            "curated_database": str(curated_path),
            "row_counts": counts,
        }
    except Exception:
        try:
            out.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        raw.close()
        out.close()

def migrate_team_names(curated_database_path: str | Path) -> dict[str, int]:
    """Apply canonical franchise names to an existing curated dimension safely.

    The migration changes only dim_team.team_name. Surrogate team_key values,
    match/season facts, bridges, and preserved raw source JSON remain untouched.
    It is transactional and safe to rerun after the names have been corrected.
    """
    curated_path = Path(curated_database_path).expanduser().resolve()
    if not curated_path.is_file():
        raise FileNotFoundError(f"Curated DuckDB not found: {curated_path}")

    connection = duckdb.connect(str(curated_path))
    try:
        available = {
            row[0] for row in connection.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'main'"
            ).fetchall()
        }
        if "dim_team" not in available:
            raise RuntimeError("Curated database is missing required table: dim_team")

        connection.execute("BEGIN TRANSACTION")
        rows = connection.execute(
            "SELECT team_key, team_name FROM dim_team ORDER BY team_key"
        ).fetchall()
        updates = [
            (canonical_team_name(str(team_name)), int(team_key))
            for team_key, team_name in rows
            if canonical_team_name(str(team_name)) != str(team_name)
        ]

        # Detect a canonical-name collision before touching the unique dimension.
        current_names = {str(name): int(key) for key, name in rows}
        for new_name, team_key in updates:
            existing_key = current_names.get(new_name)
            if existing_key is not None and existing_key != team_key:
                raise RuntimeError(
                    f"Canonical team name {new_name!r} already belongs to "
                    f"team_key {existing_key}; migration rolled back."
                )

        connection.executemany(
            "UPDATE dim_team SET team_name = ? WHERE team_key = ?",
            updates,
        )
        connection.execute("COMMIT")
        return {
            "teams_checked": len(rows),
            "teams_updated": len(updates),
        }
    except Exception:
        try:
            connection.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        connection.close()
