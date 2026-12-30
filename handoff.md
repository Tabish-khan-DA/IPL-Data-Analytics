# IPL Data Analytics — Project Handoff

**Purpose:** This file is the working handoff for a new ChatGPT session or developer. Read this file and `AGENTS.md` before doing any project work. `AGENTS.md` contains the governing rules; this file explains the project, the codebase, verified achievements, current state, decisions, and next actions.

**Repository:** [Tabish-khan-DA/IPL-Data-Analytics](https://github.com/Tabish-khan-DA/IPL-Data-Analytics)  
**Authoritative branch:** `main`  
**Latest known GitHub commit at handoff creation:** `fdf1a2fb1043e246d4ca138dbd50bb9992fe82d7`  
**User's local project folder (as last reported):** `C:\Users\tabis\OneDrive\Desktop\IPL-Data-Analytics-main`  
**Python environment:** Conda environment named `dataanalysis`; recent notebook execution used Python 3.12.  
**Database:** DuckDB. **Applications:** Streamlit and planned Tableau.

---

## 1. How the next assistant must work

1. Read `AGENTS.md` in full before making changes. It is the governing contract and includes non-negotiable rules.
2. GitHub `main` is the source of truth. Inspect the current branch and relevant files before changing anything.
3. The user wants continuity and direct execution, not repeated explanations or unnecessary rabbit holes. Keep explanations in simple English, be concise, and work one issue/step at a time.
4. Do not ask the user to repeat information already recorded here or in `AGENTS.md`.
5. Do not assume a local database state from code, notebook outputs, or an earlier conversation. Distinguish:
   - code committed to GitHub;
   - database changes executed locally;
   - database binary actually committed to GitHub;
   - app behavior actually run and verified.
6. Do not claim local execution. The user runs local commands/notebook cells and supplies output. GitHub connector actions can read/write repository files on GitHub but cannot execute code on the user's Windows laptop.
7. Never use destructive Git commands, especially `git clean`. Do not use `git reset --hard` unless the user's local work is confirmed safely committed/preserved and the user has agreed to synchronize.
8. Never use `git add .` blindly. Inspect status and stage intentional files. Preserve all project artifacts. The repository's hard rule says no project files may be silently excluded; explain genuine GitHub file-size/licensing restrictions and agree a visible alternative.
9. Do not change raw data or raw DuckDB. Do not rebuild the full curated database without explicit approval and a verified backup/rollback plan.
10. Use `match_key` for joins and alignment. Never align data by DataFrame index/position.
11. When giving local Git instructions, provide exact commands and wait for the user's output before claiming success.
12. Do not make unrelated refactors or add features without approval. Meaningful comments and docstrings are required for code; notebooks need explanatory Markdown and comments.
13. Preserve all original Cricsheet source information. Never filter fields or nested structures out of raw ingestion.
14. Keep `AGENTS.md` current when project-wide rules, verified schema decisions, or important validation findings change. Update this handoff when significant progress is made.

---

## 2. Project objective and architecture

The goal is a maintainable IPL analytics platform with two outputs:

- **Streamlit:** interactive analytical application.
- **Tableau:** governed BI dashboards and workbooks, planned.

Both must consume the same curated data and shared analytical definitions. Shared transformation and metric logic belongs outside the app folders.

The approved data flow is:

```text
Cricsheet IPL JSON + Cricsheet Register CSVs
                 |
                 v
             data/raw/
       original files + raw_ipl.duckdb
                 |
       inspect / profile / validate
       notebooks; approved logic in
       reusable transformation modules
                 |
                 v
            data/curated/
          curated_ipl.duckdb
                 |
           +-----+-----+
           |           |
        Streamlit    Tableau
```

There are exactly two data stages: `data/raw/` and `data/curated/`. Do not introduce staging or cleaned folders/databases.

### Source provider and preservation

- Selected source: Cricsheet IPL JSON archive: https://cricsheet.org/downloads/ipl_json.zip
- Four Cricsheet Register files: `people.csv`, `names.csv`, `venues.csv`, `venue_names.csv`.
- Original ZIP, all archive members, all four original CSVs, manifests, and complete match JSON documents are preserved.
- `raw_matches.raw_json` is the complete match source document.
- Raw section tables retain complete parent JSON payloads such as `info_json`, `innings_json`, `over_json`, `delivery_json`, and nested JSON for uncommon/optional records.
- Cricsheet IDs should be used for identity resolution when available. Do not join people by display name alone.
- Retain attribution and comply with Cricsheet's licence. Check current terms before redistribution.
- Sportradar is not the selected provider; its connector folder is a placeholder.

---

## 3. Repository layout and code responsibilities

This is based on the current GitHub tree and inspection of the principal source files. A folder containing only `.gitkeep` is reserved structure, not implemented functionality.

### Root files

- **`AGENTS.md`** — governing project rules, architecture constraints, working method, current curated schema, team analytics requirements, and match-result/missingness findings. Read first.
- **`README.md`** — overview, repository layout, data flow, raw preservation, ingestion setup, and Streamlit launch instructions. Note: README describes curated work as notebook-produced in places; approved repeatable production transformations are intended to live in pipeline modules. Keep README aligned as orchestration matures.
- **`requirements.txt`** — DuckDB, Streamlit, Pandas, Plotly runtime dependencies.
- **`.gitignore`** — intentionally contains no exclusion patterns. Project files and data are not to be silently ignored.
- **`src/paths.py`** — canonical portable path constants. Import `PROJECT_ROOT`, `DATA_ROOT`, `RAW_DATA_ROOT`, `CURATED_DATA_ROOT`, `RAW_DATABASE_PATH`, and `CURATED_DATABASE_PATH`; do not hard-code machine-specific paths.

### Cricsheet connector

- **`connectors/cricsheet/downloader.py`**
  - Downloads Cricsheet IPL archive and four Register CSVs.
  - Uses SHA-256 checksums and manifests to validate/reuse caches.
  - Extracts every ZIP member and validates JSON files without rewriting their content.
  - Rejects path traversal, unsafe separators/NULs, and symbolic-link members.
  - Uses temporary locations and replaces cached files after successful validation.
  - Register CSVs are checked for required columns and row counts.
  - Source files remain under `data/raw/`.

- **`connectors/sportradar/`** — reserved placeholder only.

### Ingestion

- **`pipelines/ingestion/ingest.py`**
  - Creates/updates `data/raw/raw_ipl.duckdb`.
  - Stores complete JSON in `raw_matches` with source filename, match ID, checksum, and load timestamp.
  - Extracts documented Cricsheet match sections into `raw_*` tables: metadata/info, dates, teams, players, officials, registry IDs, events, outcomes, toss, bowl-outs, supersubs, missing-data details, innings, absent-hurt players, penalties, targets, powerplays, miscounted overs, overs, deliveries, extras, reviews, replacements, wickets and wicket fielders.
  - Loads four Register datasets into people, person-name variants, venue and venue-name-variants tables.
  - Preserves complete JSON/CSV row payloads to retain optional and future fields.
  - Uses checksum and schema-version state to skip unchanged files, refresh changed files, and backfill older JSON-only databases without downloading again when cached source files are valid.
  - Raw ingestion must not apply business cleaning, normalization, inferred values, analytical rules, or lossy deduplication.
  - Entry point documented as `python -m pipelines.ingestion.ingest`; `--force` requests a fresh archive download.

### Curated transformation modules

- **`pipelines/transformation/curate.py`**
  - Defines/builds the core curated model from raw data.
  - Raw database must be opened read-only; curated writes are separate.
  - Includes targeted `migrate_team_names(curated_database_path)`, which transactionally changes only `dim_team.team_name`, preserves surrogate keys/relationships, detects canonical-name collisions, and is repeatable.
  - Also contains the core curated build and targeted super-over outcome migration described in `AGENTS.md`.
  - Do not run a full curated build without explicit user approval and verified backup/rollback plan.

- **`pipelines/transformation/team_identity.py`**
  - Explicit historical franchise aliases:
    - Delhi Daredevils → Delhi Capitals
    - Kings XI Punjab → Punjab Kings
    - Royal Challengers Bangalore → Royal Challengers Bengaluru
    - Pune Warriors → Pune Warriors India
    - Rising Pune Supergiants → Rising Pune Supergiant
  - `canonical_team_name()` applies only explicit mappings; no fuzzy matching. Raw source names remain preserved.

- **`pipelines/transformation/team_analytics.py`**
  - `build_team_analytics_tables(curated_database_path)` transactionally replaces only two derived tables:
    - `fact_team_match_performance`: one row per team per match.
    - `fact_team_season_performance`: one row per team per season.
  - Excludes Super Over innings from regular innings totals and records Super Over statistics separately.
  - Calculates team/opponent, match result, runs, wickets, legal balls, runs conceded, economy, Super Over outcomes, season aggregates, win/loss percentages, run rate, furthest stage and champion flag.
  - Economy uses bowler-charged runs and legal balls; byes, leg-byes and penalty runs are excluded from bowler-charged runs.
  - Consecutive Super Over innings are paired into rounds; final decisive round scores are stored separately; winner is based on explicit Cricsheet eliminator, not inferred from aggregate scores.
  - Builder checks required core tables, duplicate match/team grain and null seasons, then commits transactionally.
  - Stage ranking is currently an explicit mapping in code. Validate against all actual stage labels before treating it as final.

- **`pipelines/transformation/match_cleaning.py`**
  - `standardize_match_season(con, start_year=None)`: updates `dim_match.season` to the calendar year derived from `match_date`, optionally scoped by year.
  - `standardize_event_stage(con, start_year=None)`: replaces NULL `event_stage` with `Round`, optionally scoped by year.
  - These are committed functions, but do not assume they have been run against the current local/GitHub curated database. Review the season rule carefully before running: Cricsheet season labels can include values such as `2020/21`; preserving source season labels as VARCHAR is an existing project rule. Do not run the season standardization without confirming the intended business meaning with the user.

- **`pipelines/transformation/match_result.py`**
  - `create_fact_match_result(con)`: creates the match-result fact table.
  - `populate_fact_match_result(con, start_year=None)`: transactionally inserts/refreshes rows from `dim_match` and `bridge_match_team`, using team participation order 1 and 2.
  - `winner_team_key = COALESCE(eliminator_team_key, winner_team_key)`.
  - Decision categories: Regular, Super Over, Tie, No Result.
  - `add_is_dls_column(con)` adds independent BOOLEAN `is_dls`; `populate_is_dls(con, start_year=None)` sets it from `outcome_method='D/L'`.
  - Important: initial create DDL and insert list do not include `is_dls`; the separate add/populate functions must run after create/populate. If table is rebuilt, rerun the D/L step.
  - The module's functions currently have docstrings but not the same explicit type annotations/commenting standard as some other modules; improve only when in scope.

### Streamlit application

- **`apps/streamlit/app.py`** — app entry point, sets page config and explicit sidebar navigation for Overview, Teams, Players, Team vs Team, Match Analysis.
- **`apps/streamlit/services/database.py`** — read-only DuckDB query helper; imports canonical curated path from `src.paths`; returns Pandas DataFrames; checks database existence.
- **`apps/streamlit/pages/overview.py`** — high-level match, franchise, calendar-year and coverage summary.
- **`apps/streamlit/pages/teams.py`** — consumes the two derived team analytics tables; team/season selectors; all-time KPIs; season KPIs; runs and wickets season trends; season table; match-by-match table.
- **`players.py`, `head_to_head.py`, `match_analysis.py`** — navigation-ready placeholders, not completed analytical pages.
- Streamlit app reads curated DB only. It must not query raw DuckDB.

### Tests

- **`tests/connectors/test_cricsheet_downloader.py`** — tests archive extraction, nested JSON preservation, licence-file preservation and ZIP path traversal rejection.
- **`tests/database/test_paths.py`** — tests portable canonical paths.
- **`tests/pipelines/test_ingest.py`** — tests raw extraction of Cricsheet sections, full JSON preservation, idempotent rerun, schema backfill, changed-source refresh, and Register CSV loading/reuse.
- **`tests/pipelines/test_team_identity.py`** — tests alias mapping and transactional/repeatable team-name migration with surrogate-key preservation.
- There is no evidence in the inspected tree of a complete test suite for curated transformation, match-result fact, team analytics, or Streamlit page behavior. Add tests when those modules are next developed, but do not claim they already exist.

### Documentation and notebooks

- **`docs/decisions/curated-database-design.md`** — original curated star-schema decision, target grains, relationships, source-preservation rationale, and initial view plan. It describes the first core version and predates later derived team/match-result facts.
- **`docs/decisions/data-pipeline-responsibilities-and-refresh.md`** — responsibilities and refresh-design decision. Read before changing ingestion/curation boundaries.
- **`notebooks/understanding_and_cleaning_data.ipynb`** — exploration, source understanding, cleaning-rule investigation and validation.
- **`notebooks/testing_curated_db.ipynb`** — curated database inspection/testing.
- **`notebooks/testing_changes.ipynb`** — recent match dimension, match-result fact and related testing work. It was substantially updated and committed in commit `55f5933`.
- Notebooks are exploration/profiling/validation workspaces; approved repeatable production logic belongs in pipeline modules. Keep Markdown explanations and meaningful code comments in notebooks.

### Reserved placeholders

The following folders currently contain placeholders or are reserved; do not describe them as implemented features:
- `analytics/calculations/`, `analytics/metrics/`, `analytics/semantic_layer/`
- `apps/streamlit/assets/`, `components/`, `tests/`
- `apps/tableau/` subfolders (workbooks, data sources, dashboards, documentation, deployment)
- `config/`
- `database/connections/`, `migrations/`, `queries/`, `schemas/`
- `docs/architecture/`, `data_dictionary/`, `data_quality/`
- `pipelines/orchestration/`, `scripts/`
- Some test subfolders are also placeholders.

The GitHub tree contains tracked Python `__pycache__/*.pyc` files. They are generated artifacts but are already tracked. Do not delete/untrack them as unrelated cleanup; any cleanup needs explicit scope and user approval.

---

## 4. Curated database model

### Core curated tables

The documented/local inventory is 12 base tables and 2 views. Core tables:

**Dimensions**
- `dim_match`: one row per match; match identity/date/season/venue/toss/winner/outcome/margin/event/stage.
- `dim_team`: canonical team identity.
- `dim_person`: Cricsheet person identity/display name.
- `dim_venue`: venue identity/name/city.

**Bridges**
- `bridge_match_team`: one row per team participating in a match; includes `team_order`.
- `bridge_match_person_role`: match/person/team/role/player order/official role and awards.

**Core facts**
- `fact_innings`: one row per match innings; batting team, runs, wickets, legal balls, penalties, target and Super Over flag.
- `fact_delivery`: one row per delivery; batter/bowler, runs, extras, legal-ball flag and preserved delivery JSON.
- `fact_wicket`: one row per wicket event; dismissed player, dismissal kind, fielders and preserved wicket JSON.

**Lineage**
- `source_match`: one row per source match document, including original JSON and checksum/source metadata.

**Views**
- `vw_match_overview`
- `vw_innings_scorecard`

### Derived analytics tables

- `fact_team_match_performance`: one row per participating team per match.
- `fact_team_season_performance`: one row per team per season.
- `fact_match_result`: one row per match, with both participating team keys, final analytical winner, decision method and D/L flag.

The first-version curated design document lists 10 physical core tables. Later additions include the two team analytics tables and `fact_match_result`. Keep documentation clear about core versus derived tables.

### Season labels

Cricsheet season is a VARCHAR label, not guaranteed to be a plain integer. Values such as `2020/21` exist. Preserve the original label in derived analytics. For chronological ordering, extract/sort by the leading four-digit year. Do not cast the complete season string to INTEGER.

---

## 5. Team analytics — design and reported local results

### Grain and metrics

`fact_team_match_performance` must contain exactly one row per `(match_key, team_key)`. Each participating team has an opponent. It includes:
- match/team/opponent keys, season/date/stage and result;
- regular innings runs scored, wickets lost, legal balls faced;
- runs conceded, legal balls bowled, wickets taken, economy rate;
- Super Over played, rounds, decisive-round team/opponent scores, won/lost/tied indicators.

`fact_team_season_performance` must contain exactly one row per `(team_key, season)`. It aggregates:
- matches, wins/losses/ties/no-results;
- total runs, wickets lost/taken, runs conceded, legal balls;
- average runs per innings, win/loss percentages, economy rate and run rate;
- Super Overs played/won/lost/tied;
- furthest tournament stage and champion flag.

Rules:
- Regular match totals exclude Super Over innings.
- Result labels are WIN, LOSS, TIE, NO RESULT, UNKNOWN. Do not call ties draws.
- Win/loss percentage denominators include all matches played; ties/no-results remain visible.
- Economy = bowler-charged runs × 6 / legal balls. Do not sum economy rates; aggregate numerator/denominator first.
- Wickets taken in the current team analytics implementation are opponent innings wicket totals; they are wickets lost by the opponent, not necessarily bowler-credited wickets. A bowler-credited metric needs a documented dismissal-kind rule from `fact_wicket`.
- Champion means winning a match whose stage is Final.
- Furthest stage uses explicit ranking, not alphabetic MAX. Validate stage labels and ordering.
- Super Over winner must come from explicit `eliminator_team_key`; do not infer winner from score when source eliminator is absent.

### User-reported local build/validation

The user previously ran the targeted super-over migration and team analytics builder locally:
- Super-over migration: 1,243 matches read; 16 matches with eliminator; 1,227 without; 0 unresolved eliminators.
- Team analytics builder: `fact_team_match_performance=2,486`; `fact_team_season_performance=166`.
- Sample match `1216517`: Mumbai Indians scored 11 in the final Super Over round and lost; Punjab Kings scored 15 and won; two rounds were played.

These are local execution results reported by the user, not proof that the GitHub binary curated database contains the same state. Full Super Over reconciliation remains outstanding.

### Dashboard requirements and status

Teams page requirements:
- All-time: seasons, titles, matches, wins, losses, ties/no-results, win percentage, average runs/innings, wickets taken, economy, Super Over record, runs/wickets season trends.
- Selected season: matches, wins/losses and percentages, ties/no-results, Super Over record, furthest stage, champion flag, runs, wickets, economy and average scoring.
- Match-by-match table.

The current `apps/streamlit/pages/teams.py` implements these broad elements, but **has not been verified by running the app against the user's latest local database**. Check table columns and outputs before declaring the page done. The app's year helper returns calendar years from `match_date`; the Teams page uses season labels from the team-season fact.

---

## 6. Match dimension missingness review

The user profiled `dim_match` with 1,243 rows. Initial null counts:

| Column | Null count | Null % |
|---|---:|---:|
| `eliminator_team_key` | 1,227 | 98.71% |
| `outcome_method` | 1,220 | 98.15% |
| `outcome_result` | 1,218 | 97.99% |
| `win_margin_runs` | 685 | 55.11% |
| `win_margin_wickets` | 583 | 46.90% |
| `event_match_number` | 74 | 5.95% |
| `city` | 51 | 4.10% |
| `winner_team_key` | 25 | 2.01% |

All initially identified null-bearing fields were investigated. These nulls were judged expected/structural; do not fill them indiscriminately.

### City

- 51 missing city records were associated with `venue_key=5` Sharjah Cricket Stadium and `venue_key=67` Dubai International Cricket Stadium, both missing city in `dim_venue`.
- User chose to populate `dim_match.city` as Sharjah and Dubai respectively in the local curated database.
- Do not introduce an automatic venue-city inference rule for future unknown venues. Investigate future missing-city cases manually.

### Event match number

- 74 nulls are all knockout/playoff stages: Final 19, Qualifier 1 16, Qualifier 2 16, Eliminator 13, Semi Final 6, Elimination Final 3, 3rd Place Play-Off 1.
- All 1,169 Round-stage records have a non-null event match number.
- This is expected; leave nulls.

### Eliminator, outcome method and result

- 16 populated `eliminator_team_key` values are tied regulation matches decided by Super Over. Preserve null for ordinary matches.
- 23 `outcome_method='D/L'` records: 13 run margins, 10 wicket margins. D/L records have a winner, null `outcome_result`, and exactly one margin field populated.
- `outcome_result`: 16 ties and 9 no-results; all other 1,218 nulls are regular-result cases. The separate `decision_method` in `fact_match_result` classifies these.
- D/L is independent from decision method; a D/L match can still be Regular.

### Margins

- Run and wicket margin fields are mutually exclusive; zero records have both populated.
- 25 matches have both margin fields null: 16 Super Over ties and 9 no-results. These are legitimate.

**Important scope distinction:** missingness review is complete; full `dim_match` quality/integrity review is not. Still required: duplicate IDs/keys, reference integrity, date consistency, types/domains and logical relationships.

---

## 7. Match-result fact table

User's goal: centralize participating teams, final winner and match decision method without removing the original result fields from `dim_match`.

### Schema

`fact_match_result`:
- `match_key` primary key
- `match_id`
- `match_date`
- `team_1_key`
- `team_2_key`
- `winner_team_key`
- `decision_method`
- `is_dls` BOOLEAN (added/populated separately)

Teams come from `bridge_match_team` using `team_order=1` and `team_order=2`. Use `match_key` for every join.

Final analytical winner:
`COALESCE(dim_match.eliminator_team_key, dim_match.winner_team_key)`.

Decision logic:
1. `outcome_result='no result'` → No Result.
2. `eliminator_team_key IS NOT NULL` → Super Over.
3. `outcome_result='tie'` and no eliminator → Tie.
4. Otherwise → Regular.

`is_dls` is true when `outcome_method='D/L'`; it is not a separate decision category.

### User-reported local validation

- 1,243 rows in `fact_match_result`.
- 2,486 rows in `bridge_match_team`: exactly two per match, 1,243 team_order 1 and 1,243 team_order 2.
- All 1,234 non-null winners are one of the two participating teams.
- Decision counts: Regular 1,218 (97.99%), Super Over 16 (1.29%), No Result 9 (0.72%), Tie 0.
- D/L: 23 TRUE, 1,220 FALSE, 0 NULL.

An earlier attempt to align result values by DataFrame position/index caused an incorrect No Result count. It was fixed by joining on `match_key`. Never use positional alignment.

### Refresh caveat

`populate_fact_match_result()` deletes/reinserts the selected scope and its INSERT column list omits `is_dls`. After a full or scoped repopulation, run `populate_is_dls()` for the same scope. `create_fact_match_result()` does not add `is_dls`; call `add_is_dls_column()` separately. Keep original `winner_team_key` and `eliminator_team_key` in `dim_match`.

---

## 8. Database inventory and audit status

The user's local inventory after prior migrations/builds was reported as **12 base tables and 2 views**:

- Dimensions: `dim_match`, `dim_person`, `dim_team`, `dim_venue`.
- Bridges: `bridge_match_person_role`, `bridge_match_team`.
- Core facts: `fact_delivery`, `fact_innings`, `fact_wicket`.
- Derived team facts: `fact_team_match_performance`, `fact_team_season_performance`.
- Source lineage: `source_match`.
- Views: `vw_innings_scorecard`, `vw_match_overview`.

The new `fact_match_result` was also locally created/reported after that inventory, so a later local inventory may have 13 base tables. Confirm rather than assuming.

### Database audit is NOT complete

User requested a careful architecture/storage audit before adding more analytics. Remaining work:
1. Every table's columns, data types, nullability and row count.
2. Table grain and key/reference relationships.
3. Dimension normalization and repeated descriptive attributes.
4. Fact overlap and intentional denormalization for query performance.
5. Source lineage/preservation, especially complete `source_match.raw_json`.
6. Cardinality, null rates, types, storage footprint and file size.
7. View definitions and dependencies.
8. Purpose/provenance of `data/curated/curated_ipl_before_team_consolidation.duckdb`.

Do not remove any columns, tables, JSON payloads, backups or derived tables until the user reviews evidence and explicitly approves a specific change. The current model has a star-schema foundation and bridge tables; do not call it a confirmed pure star or snowflake schema without inspecting actual relationships and normalization.

---

## 9. Current GitHub state and synchronization

Recent commits:
- `55f5933` — added `notebooks/testing_changes.ipynb` changes and new `match_cleaning.py`, `match_result.py`.
- `fdf1a2f` — updated `AGENTS.md` with Section 17 documenting match-result and missingness findings.

At handoff creation, GitHub `main` was verified at:
`fdf1a2fb1043e246d4ca138dbd50bb9992fe82d7`.

The user's last local Git report before the two GitHub commits:
- Local HEAD and `origin/main` were both `12caea461ed582bdc90d028eb043beac47671d7a`.
- User committed and pushed `55f5933` successfully.
- The assistant then directly updated GitHub `AGENTS.md`, creating `fdf1a2f`.
- Therefore the user's local clone is likely one commit behind after the direct AGENTS update, but this must be checked before pulling.
- Earlier untracked local files included a DuckDB `.wal` and Python `__pycache__` files. They were not staged in the user's push. Do not delete them blindly. The user's local curated DB was reported modified at that earlier point; inspect current status before sync.
- The GitHub tree has a committed `data/curated/curated_ipl.duckdb` blob (about 44.3 MB) and a historical pre-consolidation DB (about 41.7 MB). Presence on GitHub does not prove the committed binary contains the user's most recent local city/match-result/team analytics updates.

### Safe next synchronization

Before any pull, from the user's project root:
```powershell
git status --short
git rev-parse HEAD
git fetch origin
git rev-parse origin/main
```

If local changes are present, inspect and preserve them first. Do not overwrite local DB/notebook work. Only after confirming safe state should the user pull/synchronize. Never use `git clean`.

---

## 10. Current priorities / open work

Recommended order, subject to user's direction:

1. **Synchronize the local clone with GitHub safely.** GitHub contains the latest handoff and `AGENTS.md`; local clone likely needs the new commit.
2. **Inspect local status and database WAL before pulling.** Preserve any user work and the active DuckDB database.
3. **Confirm latest curated table inventory**, including `fact_match_result`, and verify whether local DB differs from the GitHub binary.
4. **Review transformation semantics before running `match_cleaning.py`.** The season function overwrites Cricsheet season labels using match calendar year; this may conflict with the established rule to preserve labels such as `2020/21`. Do not run until clarified.
5. **Add repeatable tests for match-result and team analytics**, including refresh behavior, D/L flag, tie/no-result/Super Over cases, two-team participation and multi-round Super Overs.
6. **Finish the curated database architecture/storage audit** described above.
7. **Reconcile the Super Over discrepancy:** prior source inspection found 17 matches with Super Over innings, while migration found 16 matches with explicit eliminator. Do not infer a winner for the unmatched case.
8. **Run and validate the Streamlit app** against the user's current curated DB. The Teams page has not yet been runtime-verified. Players, Team vs Team and Match Analysis remain placeholders.
9. Continue building descriptive analysis with defensible metric definitions and documented analytical grain. Avoid decorative or meaningless charts.

---

## 11. Commands and operating notes

From repository root:

Install dependencies:
```powershell
pip install -r requirements.txt
```

Run ingestion (reuses valid cache):
```powershell
python -m pipelines.ingestion.ingest
```

Force fresh Cricsheet archive download only when explicitly intended:
```powershell
python -m pipelines.ingestion.ingest --force
```

Launch Streamlit:
```powershell
streamlit run apps/streamlit/app.py
```

Before claiming a test passes, run it and inspect output. Existing tests use pytest/unittest-compatible patterns; a likely test command is:
```powershell
pytest
```
Do not claim the full test suite passed unless the user runs it and shares results (or execution is genuinely available).

---

## 12. Final handoff reminders

- GitHub main is authoritative; check its current head before work.
- `AGENTS.md` governs all rules. This file is a detailed context companion, not a replacement.
- Raw source files and raw DuckDB are immutable.
- The curated DB is separate; local execution and GitHub binary state are not interchangeable.
- Preserve all source information and all project artifacts.
- Do not use positional joins; use keys, especially `match_key`.
- Do not invent validation, test, database or UI results.
- Do not run broad rebuilds or destructive Git operations without explicit approval.
- User prefers direct, simple, stepwise collaboration. Avoid unnecessary back-and-forth and do the work that can be done directly.
