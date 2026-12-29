# Curated IPL Database Design

## Decision

Use a **small analytical star schema** in `data/curated/curated_ipl.duckdb`.

The notebooks remain the workspace for inspecting source data, testing transformation rules, and validating results. Approved repeatable transformations belong in shared pipeline modules; `curate.py` orchestrates curated database builds. This document describes the curated structure and does not itself run a pipeline.

The design deliberately starts with the core match, player, innings, and delivery data. Add derived tables only when a real analytical requirement justifies them.

## Data flow

```text
data/raw/raw_ipl.duckdb
        |
        | notebook reads raw tables (read-only)
        | validates and transforms all available matches
        v
data/curated/curated_ipl.duckdb
        |
        +--> Streamlit
        +--> Tableau
```

- Raw remains unchanged and is the source of truth.
- The curated database contains everything the applications need, including a copy of each complete original match JSON document.
- Applications read curated data only. They do not need to open the raw database.
- Rebuilding or refreshing curated data requires reading raw data again.

## Core tables

There are **10 physical tables** in the first version.

| Table | Grain (one row represents) | Purpose |
|---|---|---|
| `dim_match` | One IPL match | Match date, season, format, venue, toss, result, winner, and match settings. |
| `dim_team` | One team identity | One central record for each team name/identity. |
| `dim_person` | One player or official identity | Stable Cricsheet person ID and centrally maintained display name. |
| `dim_venue` | One venue identity | Stable Cricsheet venue ID, venue name, and city. |
| `bridge_match_team` | One team participating in one match | Connects matches to their two (or, where source data requires, participating) teams. |
| `bridge_match_person_role` | One person in one match in one role | Records playing-XI membership, team, player order, officials, and player of the match. |
| `fact_innings` | One innings in one match | Batting team, runs, wickets, legal balls, extras, penalties, target, and super-over status. |
| `fact_delivery` | One delivery event | Batter, non-striker, bowler, runs, extras by type, legal-ball flag, and delivery order. |
| `fact_wicket` | One wicket event on a delivery | Dismissed player, dismissal kind, and fielder details. A delivery can contain more than one wicket event. |
| `source_match` | One original Cricsheet match document | Complete original JSON, source filename, checksum, and source metadata for lossless traceability. |

## Relationships

```text
dim_match --------< bridge_match_team >-------- dim_team
    |
    +------------< bridge_match_person_role >-- dim_person
    |
    +------------< fact_innings >--------------- dim_team
    |                    |
    |                    +----< fact_delivery
    |                               |
    |                               +----< fact_wicket
    |
    +------------< source_match

dim_venue --------< dim_match
```

All fact and bridge tables use stable surrogate keys for joins. Keep the original Cricsheet match ID as a unique business key in `dim_match`; keep Cricsheet person and venue identifiers in their dimensions.

## Important design rules

1. **Never join people by display name.** Use the Cricsheet person identifier from the match registry and reference registers whenever it exists.
2. Keep a project-generated `person_key` even when a Cricsheet ID exists. If a person cannot be resolved safely, keep that record explicitly unresolved; do not merge people just because their names look alike.
3. Store a person's display name once in `dim_person`. A correction to that name then appears everywhere through joins.
4. Use `bridge_match_person_role` for players and officials. A player row includes their team and playing order; an official row records the official role. A person can have multiple roles in a match.
5. A delivery is one source delivery event, not necessarily one legal ball. Wides and no-balls remain separate delivery events. Store the over index and delivery sequence so the original order is preserved.
6. Keep individual extras as separate numeric columns in `fact_delivery` (wides, no-balls, byes, leg-byes, penalty) as well as total extras. Do not infer a missing extras type as a source fact.
7. Store one row per wicket in `fact_wicket`; do not assume one wicket per delivery.
8. Preserve the complete match JSON in `source_match`. Structured tables make analysis convenient; the JSON protects optional, uncommon, and future source fields.
9. Do not store calculated scorecards redundantly in the first version. Build batting and bowling scorecards as SQL views from the facts and match-player bridge, then materialize only if measured performance requires it.
10. Do not add a separate date dimension, over table, partnership table, innings-phase table, or alias table in version one. The match date belongs in `dim_match`; over and delivery order belong in `fact_delivery`. Add derived structures later only after validating the required business rules.

## First-version analytical views

Create these views after the core tables have been populated and validated:

- `vw_match_overview`: match, teams, venue, toss, and result.
- `vw_innings_scorecard`: innings totals, wickets, legal overs, and extras.
- `vw_batting_scorecard`: all players in the match innings, including DNB players, with runs, balls, boundaries, strike rate, and dismissal.
- `vw_bowling_scorecard`: bowler figures with legal balls, runs conceded, wickets credited, maidens, and economy.

Partnerships, fall-of-wickets summaries, phase analysis, and leaderboards can be added after their calculation rules have been tested against known scorecards.

## Notebook implementation sequence

1. Inspect the actual raw table schemas and row counts; do not assume a column exists based only on its name.
2. Confirm the source-to-target mapping and identity-resolution rules. Historical IPL franchise aliases are applied through `pipelines/transformation/team_identity.py`; raw source names remain unchanged in the preserved JSON.
3. Create the 10 curated tables in a transaction.
4. Load dimensions and bridges before facts.
5. Transform every available match, not just the sample match used during exploration.
6. Validate match counts, innings counts, delivery counts, wicket counts, team totals, and scorecards against the raw source.
7. Build the analytical views only after the underlying tables pass validation.
8. Close the raw connection without writing to it. Confirm that the applications can query the curated database independently.

## Scope boundary

This is the initial target design, not a claim that the curated database has already been created or populated. The next notebook implementation must be based on the actual raw database schema and verified Cricsheet records. Do not run the earlier unverified all-in-one ETL cell.
