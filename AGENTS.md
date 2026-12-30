# AGENTS.md — IPL Data Analytics

## 1. Project purpose
Build one maintainable IPL cricket analytics platform with two end-user applications:
- Streamlit: interactive analytical application.
- Tableau: business-intelligence dashboards and workbooks.

Both applications consume the same curated data and shared metric definitions.

## 2. Non-negotiable repository workflow
- GitHub repository `Tabish-khan-DA/IPL-Data-Analytics`, branch `main`, is the single source of truth.
- Inspect the current GitHub state before every change.
- Make requested repository changes directly on GitHub `main`; do not claim that GitHub changes update a local clone.
- Never make unrequested changes, delete user work, or perform destructive operations without explicit instruction.
- After each implementation, verify the resulting branch head and repository files before reporting completion.
- Give exact pull, run, and test instructions only after verifying the committed state.

## 3. Architecture principles
- Keep responsibilities separate and modules cohesive.
- Streamlit and Tableau are separate applications; neither should own shared business logic.
- Put reusable ingestion, transformation, data-access, and analytical logic in shared platform modules.
- Avoid duplicated KPI definitions. Maintain shared, documented metric definitions.
- Prefer simple, maintainable architecture over premature abstraction or unnecessary services.
- Keep provider-specific code behind the connector boundary.

## 4. Data provider and source preservation
- Cricsheet is the selected source for IPL match data.
- Use Cricsheet's official IPL JSON archive: https://cricsheet.org/downloads/ipl_json.zip.
- Also preserve Cricsheet's four reference-register CSV files: https://cricsheet.org/register/people.csv, https://cricsheet.org/register/names.csv, https://cricsheet.org/register/venues.csv, and https://cricsheet.org/register/venue_names.csv.
- Preserve the original ZIP archive and every file included in it. Do not filter or discard source fields, nested objects, arrays, optional attributes, or source metadata.
- Validate downloaded files without rewriting or reducing the source JSON.
- Retain Cricsheet attribution and licence notices. Check current licence terms before redistributing data or derived databases.
- Do not reintroduce Sportradar integration unless the user explicitly changes the provider decision.

## 5. Approved data architecture
- Use only `data/raw/` and `data/curated/`. Do not create or use staging or cleaned data folders/databases.
- `data/raw/` contains the untouched Cricsheet IPL ZIP, all extracted source files, the match-download manifest, all four original Cricsheet Register CSVs under `register/`, the register manifest, and `raw_ipl.duckdb`.
- The raw DuckDB must preserve one complete Cricsheet JSON document per row in `raw_matches.raw_json`. Never clean, filter, reduce, or overwrite the original source documents.
- In addition to the complete source documents, expose all documented Cricsheet JSON sections as separate `raw_*` tables. Cover match metadata and info; dates, teams, players, officials and registry IDs; event, outcome, toss, bowl-out, supersub and missing-data details; innings, absent-hurt players, penalty runs, targets, powerplays and miscounted overs; overs and deliveries; delivery extras, reviews and replacements; wickets and fielders.
- Parent extraction tables must retain their complete source JSON section (for example, `info_json`, `innings_json`, `over_json`, and `delivery_json`) so optional and future fields remain available even before dedicated columns are added.
- Load the complete Cricsheet Register into `raw_cricsheet_people_registry`, `raw_cricsheet_person_name_variants`, `raw_cricsheet_venue_registry`, and `raw_cricsheet_venue_name_variants`. Preserve every CSV row and every source column in a JSON row payload; expose Cricsheet and external IDs for joins. The Register covers Cricsheet's wider people and venue data, not only IPL records.
- Use checksums for all four Register CSVs and skip unchanged files. Download a Register file again only when its local cache is missing or invalid, or when the user explicitly requests a forced refresh.
- Raw extraction is not cleaning or analytical transformation. Do not apply business rules, normalize names, infer missing values, filter records, or deduplicate source events during raw ingestion.
- Ingestion must be idempotent: reuse the existing raw database, skip unchanged source files, and insert or update only new or changed source files.
- Maintain a schema-version ledger so an existing JSON-only raw database can be backfilled into the `raw_*` extraction tables without requiring another archive download when the local source cache is valid.
- Notebooks are the workspace for exploration, profiling, testing candidate cleaning rules, validation, feature engineering, and analysis. Do not silently apply cleaning rules without inspecting the actual data and documenting the rationale.
- Approved, repeatable production cleaning and transformation rules must live in reusable pipeline modules so historical and newly ingested data pass through the same logic. Notebooks document and validate the investigation; notebook-only transformations are not the production refresh mechanism.
- `pipelines/transformation/curate.py` is the curated-build orchestration entry point. Keep it focused on coordinating transformations, transactions, and validation; move cohesive domain-specific cleaning/transformation logic into focused modules as the rules are established. Do not create a monolithic miscellaneous `cleaning.py` or premature abstractions.
- The intended responsibilities and future incremental-refresh design are documented in `docs/decisions/data-pipeline-responsibilities-and-refresh.md`.
- Streamlit and Tableau read analysis-ready data from the curated database, not directly from raw JSON.
- Keep exactly one top-level `notebooks/` folder. Do not create subfolders inside it unless explicitly requested.

## 6. Application boundaries
- Streamlit-specific pages, UI components, assets, and app services belong under `apps/streamlit/`.
- Tableau workbooks, published data-source assets, dashboards, documentation, and deployment material belong under `apps/tableau/`.
- Keep shared calculations and semantic definitions outside both application folders.

## 7. Code quality
- Use clear names, small focused modules, and explicit interfaces.
- Add useful comments for non-obvious logic and docstrings for public modules, classes, and functions.
- Avoid comments that merely repeat the code.
- Keep configuration separate from source code.
- Read secrets from environment variables; never hard-code credentials.
- Add automated tests for important ingestion behavior, data contracts, database behavior, and shared metrics.

### Portable paths and notebook connections
- All repository file-system paths must be portable and project-relative. Never hard-code machine-specific absolute paths such as drive letters, user-profile directories, home directories, or paths copied from one developer's computer.
- Use `pathlib.Path` and derive the repository root from the current working directory or the current module's `__file__`; construct repository paths from that root (for example, `project_root / "data" / "raw" / "raw_ipl.duckdb"`).
- Define canonical repository, raw-data, curated-data, and database locations once in `src/paths.py`. Production modules must import and reuse those constants instead of independently rebuilding data paths or database filenames. A minimal `__file__`-based bootstrap in an application entry point is permitted only to make the repository package importable; it must not define separate data locations.
- Notebooks must discover the project root and define reusable path variables once. Subsequent cells must reuse those variables rather than repeat absolute paths or introduce a second hard-coded path.
- Notebook cells must reuse an established DuckDB connection and imported libraries when they are already available in the kernel. Do not repeatedly reconnect, re-import, or overwrite established variables without a reason.
- Keep provider URLs and other external endpoints in the connector or configuration layer; this rule concerns local file-system paths and does not mean external URLs should be converted into relative paths.

## 8. Documentation
- Update README and relevant docs when architecture, setup, data contracts, or behavior changes.
- Record important architectural choices and their rationale under `docs/decisions/`.
- Document source fields, types, quality expectations, and transformation rules.
- Clearly distinguish verified behavior from assumptions and pending decisions.

## 9. Change discipline
- Implement only the scope explicitly approved by the user.
- Do not invent datasets, API capabilities, cleaning rules, or analytical results.
- Do not add production code merely to populate the initial folder structure.
- Keep this file current when project-wide non-negotiable rules change.

## 10. Mandatory code and notebook documentation rules
- Whenever code is written or modified, include meaningful comments that explain its purpose, important logic, assumptions, and non-obvious decisions.
- Add docstrings to public modules, classes, and functions.
- Do not add meaningless comments that simply restate individual lines; comments must help another person understand and maintain the project.
- Every notebook must use Markdown cells to explain its objective, context, workflow, key steps, findings, and conclusions.
- Notebook code cells must include meaningful comments explaining important operations, cleaning choices, assumptions, and transformations.
- A notebook must be understandable to someone who downloads the repository without needing a separate verbal explanation.
- Keep notebook outputs and execution state suitable for a clear, reproducible project review.

## 11. GitHub completeness and no-ignored-files rule (HARD RULE)
- GitHub repository `Tabish-khan-DA/IPL-Data-Analytics`, branch `main`, must contain the complete project record. GitHub is the single source of truth; local-only project work is not acceptable.
- Nothing in this project may be silently excluded from Git. Do not use `.gitignore` patterns to hide or omit files, folders, notebooks, databases, DuckDB files, archives, datasets, outputs, manifests, or other project artifacts. The repository `.gitignore` must contain no exclusion rules.
- All project files, including `data/raw/`, `data/curated/`, `raw_ipl.duckdb`, `curated_ipl.duckdb`, backups, notebooks, scripts, test files, and generated deliverables, must be added, committed, and pushed to GitHub when created or updated. Do not treat databases or data files as local-only by default.
- After creating or modifying any project file, check `git status` and verify that the file is tracked and committed; then verify that the file is visible on GitHub `main`. Never assume a local file is on GitHub.
- Do not leave essential or completed project work only on a local machine. If the user creates a file locally, help them commit and push it rather than treating it as outside the project.
- Platform limits (for example, GitHub's per-file or repository size restrictions) and legal restrictions are the only reasons a file may not be stored directly in the repository. Never silently ignore or omit such a file: explain the exact restriction, preserve the artifact, and agree a visible, reproducible alternative with the user before proceeding.
- Preserve required source attribution and licence notices. Do not upload material where redistribution is prohibited; identify the exact restriction and obtain an approved alternative rather than silently excluding it.

## 12. User authorization and evolving rules
- Do not make changes the user has not explicitly requested or approved. Do not expand the scope, refactor unrelated areas, rename or delete files, or add extra features without permission.
- The user may add or revise project rules over time. When the user explicitly gives a new project-wide rule, update this `AGENTS.md` while preserving existing rules unless the user instructs otherwise.
- Treat the latest approved `AGENTS.md` on GitHub `main` as the governing project instruction set.

## 13. GitHub-to-laptop synchronization
- GitHub `main` is the authoritative source of truth. The local laptop copy must be made to match the verified GitHub `main` state when the user asks to pull/synchronize.
- Use `git fetch origin && git reset --hard origin/main` only after confirming the user's local changes are committed or otherwise safely preserved.
- Do not use `git clean`, especially `git clean -ffdx`: it deletes untracked and ignored files and can destroy project data. Since this project has a no-ignored-files rule, synchronization must never silently delete local project artifacts.
- Do not claim synchronization has happened on the laptop until the user has run the command and confirmed its result.
- Do not claim synchronization has happened on the laptop until the user has run the command and confirmed its result.
- If the repository's default branch or remote name is verified to differ from `main` or `origin`, adapt the command to the verified values rather than guessing.


## 14. Active project memory — curated IPL database and Team analytics

This section is temporary project working memory. Keep it current throughout the project. Read it before every repository change. The user may remove it after project completion.

### Curated database contract (verified from the current curation DDL)

The curated DuckDB is `data/curated/curated_ipl.duckdb`. It is derived from, and must never overwrite, `data/raw/raw_ipl.duckdb`. Core curated tables currently defined by `pipelines/transformation/curate.py`:

- `dim_match`: one row per match; match identity, date, season, venue, toss, winner, outcome, margin, event and stage.
- `dim_team`: canonical analytical team identity.
- `dim_venue`: venue identity and display name.
- `dim_person`: Cricsheet person identity and display name.
- `bridge_match_team`: team participation and source order per match.
- `bridge_match_person_role`: players, officials and awards associated with matches.
- `fact_innings`: one row per match innings; batting team, total/batter/extras/penalty runs, wickets, legal balls, super-over flag and target.
- `fact_delivery`: one row per delivery; batter/bowler/person keys, runs, extras, legal-ball flag and preserved delivery JSON.
- `fact_wicket`: one row per wicket event; dismissed player, dismissal kind, fielders and preserved wicket JSON.
- `source_match`: source file, checksum, load timestamp and complete original match JSON.

Existing views: `vw_match_overview` and `vw_innings_scorecard`.

Historical team aliases currently applied in production curation by `pipelines/transformation/team_identity.py`:
- Delhi Daredevils → Delhi Capitals
- Kings XI Punjab → Punjab Kings
- Royal Challengers Bangalore → Royal Challengers Bengaluru
- Pune Warriors → Pune Warriors India
- Rising Pune Supergiants → Rising Pune Supergiant

The existing curated database must use the same canonical names. Apply the targeted, repeatable `migrate_team_names()` function in `pipelines/transformation/curate.py` after updating the identity mapping. It updates only `dim_team.team_name`, preserves every `team_key` and dependent fact/bridge row, and fails on canonical-name collisions. Do not rebuild the curated database for a display-name correction.

Do not assume that a local curated database has been rebuilt after a code change. Code changes and database migrations/builds are separate. Never run a full curated rebuild without explicit user authorization and a verified backup/rollback plan.

### Team analytics deliverable and grain

The user requires actual reusable analytical tables, not dashboard-only ad hoc SQL. The intended derived tables are:

1. `fact_team_match_performance`: exactly one row per team per match. Includes match/team/opponent keys, season/date/stage, result, regular-innings runs scored, wickets lost, legal balls faced, runs conceded, legal balls bowled, wickets taken, economy rate, and super-over played/won/lost/tied flags and scores.
2. `fact_team_season_performance`: exactly one row per team per season, aggregated from the match table. Includes matches, wins/losses/ties/no-results, total runs, wickets lost/taken, runs conceded, legal balls, average runs per innings, win/loss percentages, economy rate, run rate, super-over played/won/lost/tied, furthest tournament stage and champion flag.

Builder: `pipelines/transformation/team_analytics.py`, function `build_team_analytics_tables(curated_database_path)`. It replaces only the two derived analytics tables transactionally and leaves core curated tables/raw data untouched. The builder and dashboard consumer have been committed to GitHub. The user previously executed the builder locally and validated the team-match and team-season grains and regular batting/bowling reconciliations. The targeted `migrate_super_over_outcomes()` migration has now been executed successfully in the user's local curated database (1,243 matches read; 16 matches with eliminator; 1,227 without; zero unresolved eliminators). The team analytics builder was then rerun successfully (2,486 team-match rows; 166 team-season rows). Match `1216517` was locally checked: Mumbai Indians 11 runs and lost; Punjab Kings 15 runs and won; two super-over rounds. This is a sample validation only; all super-over matches still require reconciliation.

### Season label handling

Cricsheet season values are labels, not guaranteed integers; values such as `2020/21` exist. Preserve season as VARCHAR in derived analytics tables. The Streamlit season selector and filters must pass exact season strings. For chronological ordering, sort by the leading four-digit start year rather than casting the complete label to INTEGER.

### Metric definitions and caveats

- Team-match grain is one row for each participating team in each match; IPL matches normally have two team rows.
- Regular match totals exclude super-over innings. Super-over statistics are separate.
- Match result categories are WIN, LOSS, TIE, NO RESULT, UNKNOWN. Do not label ties as draws.
- Win percentage = wins / matches played × 100; loss percentage = losses / matches played × 100. Keep ties/no-results visible; do not silently remove them from the denominator.
- Bowling economy = bowler-charged runs conceded × 6 / legal balls bowled. Byes, leg-byes and penalty runs are excluded from bowler-charged runs. Do not sum economy rates; aggregate numerator and denominator first.
- Runs per match / average runs per innings must state the unit clearly. Team innings averages should not be mislabeled as average match score.
- Wickets taken currently use opponent innings wicket totals; this represents wickets lost by the opponent, not necessarily bowler-credited wickets. If the dashboard needs bowler-credited wickets, derive them from dismissal kinds in `fact_wicket` with a documented exclusion rule.
- Cricsheet's explicit super-over winner is stored in `info.outcome.eliminator`; preserve it as `dim_match.eliminator_team_key`. The repeatable `migrate_super_over_outcomes()` migration populates this field in an existing curated database from preserved `source_match.raw_json`, without rebuilding core curated tables.
- Team-match super-over score fields represent the final decisive super-over round only. Consecutive super-over innings are paired in innings order into rounds; `super_over_rounds` records how many rounds were played. Determine win/loss from `eliminator_team_key`, not cumulative score comparison. If the source eliminator is absent, do not infer a winner from aggregated runs.
- Furthest stage must use an explicit ordered mapping, not alphabetic MAX. Validate the stage labels present in actual Cricsheet records and refine the mapping if needed.
- A team is champion only if it wins a match whose event stage is Final.
- Do not invent a metric called “total economy”; economy is a rate. Use economy rate and show its numerator/denominator basis.

### Team dashboard requirements from the user

All-time selected-team summary:
- seasons played, IPL titles, matches played, wins, losses, ties/no-results, win percentage;
- average runs per innings / scoring, wickets taken, average economy rate;
- super overs played, won, lost (and tied if applicable);
- season trend charts for runs scored and wickets taken.

Selected-season summary:
- matches, wins, losses, win percentage, loss percentage, ties, no-results;
- super overs played/won/lost;
- furthest round/stage reached and champion yes/no;
- total runs, wickets taken, economy rate and scoring average/rate;
- a meaningful match-level table. Do not reintroduce meaningless match-ID charts or “wickets taken vs wickets lost” charts without a user-approved analytical question.

The existing `apps/streamlit/pages/teams.py` has been rewritten to read the two derived analytical tables. It now presents all-time KPIs, selected-season KPIs, runs/wickets season trends, a season table and a match-level table. The page has NOT yet been run against the user's database; verify all columns and outputs after the table builder runs. Do not add arbitrary charts or decorative KPI cards. The user wants data-first analysis and meaningful labels.

### Required validation before completion

- Compare row counts: team-match rows should equal the sum of team participations in `bridge_match_team`; team-season rows should equal distinct team-season combinations in team-match.
- Assert unique `(match_key, team_key)` in team-match and unique `(team_key, season)` in team-season.
- Check each match has expected team participation count and no unexpected null season/team keys.
- Reconcile team runs and wickets to `fact_innings` by match and batting team, excluding super-over innings from regular totals.
- Reconcile bowling legal balls and charged runs to `fact_innings` and `fact_delivery`.
- Manually inspect every super-over match and validate winner/loss flags, including multiple super-over cases.
- Validate champion and stage outputs against final-stage match records and actual stage labels.
- Verify totals and sample teams/seasons in DuckDB before wiring UI.
- Do not claim local or GitHub binary database contents were updated unless an actual database build/migration was run and its artifact is verified.

### Working method

Before each change: read this AGENTS.md, inspect the current GitHub files and relevant code, state the intended scope, implement only the approved task, validate, then verify the GitHub commit and file contents. Keep this section updated with verified schema changes, metric decisions, validation findings and remaining work. Never ask the user to upload a large database when the schema and code are already available in the repository; use the user's local environment for runtime validation only when direct database access is genuinely unavailable.


## 15. Repository map — verified current GitHub main

This section describes the current tracked project layout and the responsibilities verified from the files on GitHub. Empty placeholder folders containing only `.gitkeep` are reserved structure, not implemented functionality.

### Project paths and responsibilities

- `AGENTS.md`: governing project rules and active working memory.
- `README.md`: project overview, repository layout, raw/curated data flow, setup, ingestion and Streamlit launch instructions.
- `src/paths.py`: the single source of portable project, raw-data, curated-data and DuckDB paths. Import `PROJECT_ROOT`, `RAW_DATA_ROOT`, `CURATED_DATA_ROOT`, `RAW_DATABASE_PATH` and `CURATED_DATABASE_PATH` from here.
- `connectors/cricsheet/downloader.py`: downloads and validates the Cricsheet IPL JSON archive, safely extracts archive members, and downloads/preserves the Cricsheet Register CSV files.
- `connectors/sportradar/`: reserved placeholder only; Sportradar is not the selected provider and no integration is approved.
- `pipelines/ingestion/ingest.py`: creates/updates the raw DuckDB, loads complete match JSON and source-preserving `raw_*` sections, loads all four Cricsheet Register datasets, tracks checksums/schema versions, and supports incremental/idempotent ingestion.
- `pipelines/transformation/curate.py`: defines and builds the core curated dimensional/fact model from raw DuckDB; includes the targeted `migrate_super_over_outcomes()` migration that reads preserved `source_match.raw_json` and populates `dim_match.eliminator_team_key`. The raw DB is opened read-only. Do not run the full curated builder without explicit approval and a verified backup/rollback plan.
- `pipelines/transformation/team_identity.py`: explicit historical franchise-name aliases and the `canonical_team_name()` function; no fuzzy matching.
- `pipelines/transformation/team_analytics.py`: creates/replaces only `fact_team_match_performance` and `fact_team_season_performance` transactionally from core curated tables. It does not rebuild raw or core curated tables.
- `apps/streamlit/app.py`: Streamlit application entry point and sidebar navigation.
- `apps/streamlit/services/database.py`: shared read-only query access to the curated DuckDB.
- `apps/streamlit/pages/overview.py`: high-level dataset coverage page.
- `apps/streamlit/pages/teams.py`: team analytics page consuming the two derived team analytical tables.
- `apps/streamlit/pages/players.py`: player-analysis placeholder; metric definitions and page implementation remain future work.
- `apps/streamlit/pages/head_to_head.py`: team-versus-team placeholder; implementation remains future work.
- `apps/streamlit/pages/match_analysis.py`: match-analysis placeholder; implementation remains future work.
- `apps/streamlit/components/`, `apps/streamlit/assets/` and `apps/streamlit/tests/`: reserved Streamlit-specific locations; currently placeholders unless tracked files are added.
- `apps/tableau/`: reserved locations for Tableau workbooks, data sources, dashboards, documentation and deployment; currently placeholder structure.
- `analytics/calculations/`, `analytics/metrics/`, `analytics/semantic_layer/`: reserved shared analytical/semantic locations; currently placeholders. Do not assume a shared semantic layer is implemented.
- `database/connections/`, `database/migrations/`, `database/queries/`, `database/schemas/`: reserved database asset locations; currently placeholders. Existing migration/build logic currently lives in the transformation module noted above.
- `notebooks/understanding_and_cleaning_data.ipynb`: exploration, cleaning-rule investigation and transformation/validation work. The user has local uncommitted notebook changes; do not overwrite them.
- `notebooks/testing_curated_db.ipynb`: curated-database inspection and testing notebook.
- `docs/decisions/curated-database-design.md`: curated database design rationale.
- `docs/decisions/data-pipeline-responsibilities-and-refresh.md`: responsibilities and refresh-design decisions.
- `tests/connectors/test_cricsheet_downloader.py`, `tests/database/test_paths.py`, `tests/pipelines/test_ingest.py`: existing automated tests for downloader, paths and ingestion.
- `config/`, `pipelines/orchestration/`, `scripts/`, and remaining test subfolders: reserved placeholders; do not imply orchestration, configuration, scripts or test suites exist beyond the files actually tracked.

### Data directories

- `data/raw/`: original Cricsheet IPL ZIP, extracted source JSON, manifests, Register CSVs and `raw_ipl.duckdb`. Treat all raw source assets as immutable source-of-truth inputs.
- `data/curated/curated_ipl.duckdb`: curated DuckDB consumed by Streamlit/Tableau.
- `data/curated/curated_ipl_before_team_consolidation.duckdb`: an existing historical database artifact in the repository. Its current purpose, provenance and retention need to be verified before any deletion or replacement.
- The repository tree also contains tracked Python bytecode under one or more `__pycache__` paths. These are generated artifacts, but they are currently tracked; do not delete or untrack them as part of unrelated work. Any cleanup requires explicit scope and must preserve the user's hard rule about GitHub project completeness.

## 16. Current curated database inventory and audit status

### Local inventory observed by the user

After the local super-over migration and team analytics build, the user queried `information_schema.tables` in their local `data/curated/curated_ipl.duckdb`. The reported inventory was 12 base tables and 2 views:

**Dimensions**
- `dim_match`
- `dim_person`
- `dim_team`
- `dim_venue`

**Bridge tables**
- `bridge_match_person_role`
- `bridge_match_team`

**Core fact tables**
- `fact_delivery`
- `fact_innings`
- `fact_wicket`

**Derived team analytics tables**
- `fact_team_match_performance`
- `fact_team_season_performance`

**Source lineage**
- `source_match`

**Views**
- `vw_innings_scorecard`
- `vw_match_overview`

This is a snapshot of the user's local database after the migration/build, not proof that the binary `curated_ipl.duckdb` committed on GitHub contains the same latest state. The user's local curated database is modified in `git status`; do not overwrite it or claim the GitHub binary has been updated unless separately verified.

### Architecture assessment — preliminary, not yet signed off

The table names and roles indicate a dimensional model with a star-schema foundation and bridge tables for many-to-many participation/roles. It may be a hybrid dimensional design. Do not call it a confirmed pure star schema or snowflake schema until foreign-key-like relationships, table grains and dimension normalization are inspected. A bridge table does not by itself make a model a snowflake schema.

The user has requested a deliberate curated-database architecture and storage audit before adding more analytics. The audit must cover:
1. Every table's columns, data types, nullability and row count.
2. Declared/implicit key relationships and table grain.
3. Dimension normalization, repeated descriptive attributes and whether any dimensions are snowflaked.
4. Fact-table overlap and whether derived facts intentionally duplicate calculations for dashboard performance.
5. Source lineage/preservation requirements, especially `source_match.raw_json`; do not remove source payloads merely because fields also appear in typed columns.
6. Column cardinality, null rates, data types, compression/storage footprint, and database file size.
7. Views and their dependencies.
8. The historical pre-consolidation database artifact and whether it is still required.

Do not remove columns, tables, JSON payloads, historical artifacts or derived tables until the user has reviewed evidence and explicitly approved a specific change. Optimisation must preserve source information and analytical correctness. Redundancy can be intentional for lineage, reproducibility or query performance.

### Latest local execution evidence

- Targeted migration output: `matches_read=1243`, `matches_with_eliminator=16`, `matches_without_eliminator=1227`, `unresolved_eliminators=0`.
- Team analytics builder output: `fact_team_match_performance=2486`, `fact_team_season_performance=166`.
- Local sample validation for match `1216517`: Mumbai Indians final super-over round score 11, Punjab Kings 15; two rounds; Mumbai Indians lost and Punjab Kings won.
- A prior source inspection found 17 matches with super-over innings, whereas the migration found 16 matches with an explicit eliminator. Reconcile the one-match difference before claiming complete super-over validation. Do not infer a winner where the source eliminator is absent.
- The user has not yet supplied the full `information_schema.columns` output, table row-count/size profiling, relationship audit, or database file-size analysis. The database optimisation audit is therefore **not complete**.

## 17. Match dimension missingness review and match-result fact

### Investigation recorded in the user's local curated database

The user completed a missing-value investigation of `dim_match` (1,243 rows) in the local curated database. All initially detected null-bearing columns were investigated:

- `eliminator_team_key`: 1,227 null (98.71%); 16 populated, all tied regulation matches decided by Super Over.
- `outcome_method`: 1,220 null (98.15%); 23 populated as D/L.
- `outcome_result`: 1,218 null (97.99%); 16 tie and 9 no result populated.
- `win_margin_runs`: 685 null (55.11%).
- `win_margin_wickets`: 583 null (46.90%).
- `event_match_number`: 74 null (5.95%).
- `city`: 51 null (4.10%).
- `winner_team_key`: 25 null (2.01%).

These nulls were investigated and judged structurally or semantically expected; do not fill them indiscriminately.

### Specific findings and decisions

- The 51 missing cities belong to Sharjah Cricket Stadium (`venue_key=5`) and Dubai International Cricket Stadium (`venue_key=67`). The user populated the local `dim_match.city` values as Sharjah and Dubai respectively. Do not introduce automatic venue-to-city inference for future unknown venues; investigate those cases manually.
- The 74 missing `event_match_number` values belong to knockout/playoff stages (Final, Qualifier 1, Qualifier 2, Eliminator, Semi Final, Elimination Final and 3rd Place Play-Off). All 1,169 Round-stage matches have a number. This is expected; do not fill.
- The 16 populated `eliminator_team_key` values are all tied matches decided by Super Over. Preserve null for matches without a Super Over.
- The 23 D/L matches have `outcome_method='D/L'`, a populated winner, null `outcome_result`, and exactly one populated margin field (13 run margins, 10 wicket margins). D/L is an independent attribute, not a mutually exclusive match decision category.
- `outcome_result` has 16 ties and 9 no-results. These align with Super Over and No Result classifications respectively.
- Run and wicket margins are mutually exclusive. There are 25 matches with both margins null: 16 Super Over ties and 9 no-results. No match has both margins populated.
- The missingness review is complete; this does not mean the entire table quality audit is complete. Duplicate keys, references, date consistency, domains and logical relationships still require validation.

### New derived table: `fact_match_result`

The user created and locally populated a new analytical fact table with one row per match (1,243 rows). Its intended columns are:

- `match_key` (primary key)
- `match_id`
- `match_date`
- `team_1_key`
- `team_2_key`
- `winner_team_key`
- `decision_method`
- `is_dls` BOOLEAN

The two participating teams are derived from `bridge_match_team` using `team_order=1` and `team_order=2`. Always join or align data using `match_key`, never positional/index alignment.

The fact table's `winner_team_key` is derived as `COALESCE(dim_match.eliminator_team_key, dim_match.winner_team_key)`. Keep both original source-derived winner fields in `dim_match`; the fact table centralizes the final analytical winner without removing lineage.

`decision_method` rules:
- `No Result` when `outcome_result='no result'`.
- `Super Over` when `eliminator_team_key` is populated.
- `Tie` when `outcome_result='tie'` and no eliminator is populated.
- `Regular` otherwise.

`is_dls` is independent of `decision_method` and is true when `dim_match.outcome_method='D/L'`. It was added and populated separately after the initial fact-table population. If the fact table is rebuilt or repopulated, run the D/L population step afterwards.

### Local validation reported

- `fact_match_result`: 1,243 rows.
- `bridge_match_team`: 2,486 rows; exactly two participating teams per match, with 1,243 team_order 1 and 1,243 team_order 2 rows.
- All 1,234 non-null winners belong to one of the match's two participating teams.
- Decision counts: Regular 1,218 (97.99%); Super Over 16 (1.29%); No Result 9 (0.72%); Tie 0.
- `is_dls`: 23 TRUE, 1,220 FALSE, 0 NULL; D/L margins are 13 runs and 10 wickets.

These are user-reported local execution results. The pushed commit contains the notebook and transformation source files, but does not by itself prove that the latest binary curated database on GitHub contains these local data changes. Verify the database artifact separately before making that claim.

### Source files committed

Commit `55f5933` added:
- `pipelines/transformation/match_cleaning.py`
- `pipelines/transformation/match_result.py`

It also updated `notebooks/testing_changes.ipynb`. Inspect these files before extending or changing their logic. The new fact table builder's initial insert does not populate `is_dls`; the separate `add_is_dls_column()` and `populate_is_dls()` functions handle that step.

