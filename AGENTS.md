# IPL Data Analytics — Agent Working Guide

Purpose: Persistent project context and working rules for any AI assistant or contributor. Read this file before writing code, changing notebooks, modifying DuckDB, or building Streamlit. Update it when the user confirms a new decision.

Repository: `Tabish-khan-DA/IPL-Data-Analytics`
Branch: `main`
Project folder on the user's machine: `C:\Users\tabis\OneDrive\Desktop\IPL Data Analytic Analytical Project`

## 1. Project status and principles

- The project is in development, not production.
- Work incrementally. Do not jump ahead to dashboards or large pipelines.
- The user's explicit decisions override assumptions and generic preferences.
- Preserve raw source data. Never silently modify it.
- Do not invent transformations, mappings, columns, or business rules.
- Keep code focused on the requested task.
- The user prefers one complete notebook cell per task.
- Do not repeat imports in every cell. The notebook already has `pd`, `json`, DuckDB, and existing objects such as `con` and `DB_PATH` in its setup.
- Avoid destructive commands. Never casually recommend `git clean -fdx`; it can delete ignored databases and data.
- Do not claim a command succeeded unless its output confirms success.

## 2. Git and source of truth

- GitHub `Tabish-khan-DA/IPL-Data-Analytics`, branch `main`, is the source of truth for tracked code.
- The user accepts resetting tracked local code to `origin/main` when required. Explain that `git reset --hard origin/main` discards local tracked changes.
- Do not use `git clean -fdx`.
- Protect local raw data and database files when syncing code.

## 3. Source data and raw ingestion

Cricsheet IPL JSON archive:
- `https://cricsheet.org/downloads/ipl_json.zip`
- Format documentation: `https://cricsheet.org/format/json/`

A previous ingestion run reported 1,243 archive matches and 1,243 raw JSON documents processed. This is a historical observation, not a guarantee of the current database count.

Intended raw-only table:

```sql
CREATE TABLE IF NOT EXISTS raw_matches (
    match_id VARCHAR PRIMARY KEY,
    source_file VARCHAR NOT NULL,
    source_sha256 VARCHAR NOT NULL,
    source_json VARCHAR NOT NULL
);
```

- `raw_matches` is the source of truth inside DuckDB.
- It stores match ID, source filename, SHA-256 source hash, and the full decoded JSON document as text.
- Original ZIP is retained under `data/raw/cricsheet/ipl_json.zip`.
- Do not claim decoded JSON text is byte-identical to original ZIP member bytes. The ZIP archive is the byte-exact source.
- Derived analysis must not modify `raw_matches`.

## 4. Paths and DuckDB

- Paths are centrally defined in `src/paths.py`. Reuse those constants; do not hardcode absolute Windows paths.
- Previously established paths: `data/raw/cricsheet` and `data/database/ipl.duckdb`.
- Notebook variables already used: `DB_PATH`, `con`, `pd`, and `json`. Inspect existing setup rather than reinitialising or re-importing unnecessarily.

### Read-only connection issue already encountered

- The notebook's `con` connection was opened read-only.
- Creating a table through it failed with: `Cannot execute statement ... attached in read-only mode`.
- Opening the same file simultaneously with a different read-write configuration failed with: `Can't open a connection to same database file with a different configuration than existing connections`.
- Before writing: inspect the existing connection setup; do not open a second connection with conflicting settings. If changing mode, close the existing connection first and reconnect using `DB_PATH` with `read_only=False`. Then verify the write by querying the table.
- The user has requested saving `matches_derived`, but a successful save has **not** been confirmed. Do not claim it is persisted.

### Previously observed database objects

A prior inventory showed:
- `deliveries` (295,732)
- `delivery_extras` (16,255)
- `ingestion_manifest` (1,243)
- `innings` (2,514)
- `match_officials` (6,187)
- `match_players` (27,909)
- `matches` (1,243)
- `player_of_match` (1,234)
- `raw_matches` (1,243)
- `wicket_fielders` (11,266)
- `wickets` (14,705)
- view `v_delivery_summary`

These counts are historical. Inspect the live database before relying on them.

- The old relational `matches` table comes from an earlier pipeline and is distinct from the exploratory pandas DataFrame `matches_derived`.
- Do not drop, overwrite, or repurpose the old `matches` table without explicit approval.
- The old processed pipeline and raw-only ingestion have coexisted in project history. Inspect current source before changing either.

## 5. Notebook DataFrame: `matches_derived`

- Built by parsing `raw_matches.source_json` into a pandas DataFrame.
- It is exploratory and has not been confirmed as saved to DuckDB.
- Known columns include: `match_id`, `team_1`, `team_2`, `match_date`, `season`, `match_type`, `venue`, `city`, `toss_winner`, `toss_decision`, `match_winner`, `won_by_runs`, `won_by_wickets`, `outcome_method`, `outcome_result`, `player_of_match`, `year`, `month`, `month_name`, `day`, `day_name`. Check the live DataFrame before relying on this list.

### Calendar-year convention

The user explicitly chose `season` as the calendar year derived from `match_date`:

```python
matches_derived["season"] = matches_derived["match_date"].dt.year
```

Follow this convention unless the user changes it. Do not silently substitute IPL season labels.

### City correction already applied

The user applied this correction to the exploratory DataFrame:

```python
venue_city_mapping = {
    "Dubai International Cricket Stadium": "Dubai",
    "Sharjah Cricket Stadium": "Sharjah"
}
matches_derived["city"] = matches_derived["city"].fillna(
    matches_derived["venue"].map(venue_city_mapping)
)
```

It fills missing city values for the Dubai and Sharjah venues. It must not alter raw JSON.

### Null-handling decisions

Previously observed:
- `outcome_method`: 1,220 null (98.15%)
- `outcome_result`: 1,218 null (97.99%)
- `won_by_runs`: 685 null (55.11%)
- `won_by_wickets`: 583 null (46.90%)
- `match_winner`: 25 null (2.01%)

The 25 missing winners previously corresponded to 16 ties and 9 no-results.
- Runs and wickets margins are alternative fields; nulls are expected depending on result.
- Do not arbitrarily fill optional outcome fields.
- Keep winner null for ties/no-results. Do not invent winners.
- Super Over results may need separate investigation if requested.

## 6. Franchise naming standard

The user's researched reference list contains 15 distinct franchises: 10 active and 5 defunct. The previously inspected unique team list contained all 15.

Canonical names:
1. Chennai Super Kings
2. Delhi Capitals
3. Gujarat Titans
4. Kolkata Knight Riders
5. Lucknow Super Giants
6. Mumbai Indians
7. Punjab Kings
8. Rajasthan Royals
9. Royal Challengers Bengaluru
10. Sunrisers Hyderabad
11. Deccan Chargers
12. Kochi Tuskers Kerala
13. Pune Warriors India
14. Gujarat Lions
15. Rising Pune Supergiant

The user has already standardised names directly in `team_1` and `team_2`. Do not repeat mapping in every analysis cell.

Confirmed mappings:
- Delhi Daredevils → Delhi Capitals
- Kings XI Punjab → Punjab Kings
- Royal Challengers Bangalore → Royal Challengers Bengaluru
- Rising Pune Supergiants → Rising Pune Supergiant
- Pune Warriors → Pune Warriors India

Separate franchises; never merge:
- Deccan Chargers ≠ Sunrisers Hyderabad
- Gujarat Lions ≠ Gujarat Titans
- Pune Warriors India ≠ Rising Pune Supergiant

Do not create `team_1_original` or `team_2_original`. The canonical names belong directly in `team_1` and `team_2`. If uncertain whether mapping was applied in the live session, inspect unique values rather than blindly applying more transformations.

## 7. Team performance analysis

The requested franchise summary includes:
- Team
- Matches played
- Won
- Lost
- Win percentage
- Number of distinct calendar years played
- List of years played

Ties and no-results can be separate columns so they are not counted as losses.
- `years_played` is the sorted list of distinct calendar years derived from `match_date`.
- `total_years_played` is the number of distinct years.
- The previously drafted win percentage used wins / matches played × 100. State the denominator; do not silently change it.
- Ties/no-results have no winner and must not be counted as wins or losses.
- Super Over outcomes may require separate investigation if requested.
- Rebuild `team_performance` from `matches_derived` when regenerating it. Do not repeatedly merge into an existing summary DataFrame; that creates `_x`, `_y`, and duplicate columns.

## 8. Persistence of `matches_derived`

The user wants the exploratory match-level DataFrame saved as a separate DuckDB table named `matches_derived`.
- A simple development-stage save/replace was requested.
- The attempted save failed because `con` was read-only. No successful save has been confirmed.
- Do not modify or replace the existing `matches` table.

Agreed future design (not implemented yet):
1. If `matches_derived` does not exist, build it.
2. If it exists and raw sources are unchanged, skip processing.
3. If source JSON is added, modified, or removed, update affected records.
4. Use `source_sha256` to detect source changes.
5. Track a transformation/processing version so code changes can trigger a rebuild.
6. Use transactions and `match_id` as the key.
7. Preserve `raw_matches`.

This incremental design is future work. Do not implement it when the user only asks for the temporary development-stage save.

## 9. Streamlit direction

- Streamlit is a future presentation layer.
- It should read persisted derived tables from DuckDB.
- Do not put expensive JSON parsing/transformation inside Streamlit.
- Do not start building the app until the user asks and the underlying data/persistence approach is ready.
- Avoid duplicating notebook transformation logic inside the dashboard.

## 10. Coding and communication rules

1. Read this file before coding or changing project files.
2. Inspect relevant existing source code and notebook setup before replacing anything.
3. Reuse `src/paths.py` and existing conventions.
4. Check imports, variables, paths, schemas, and connection mode when they matter.
5. For notebook tasks, provide one complete cell.
6. Do not repeat franchise mapping after it has been applied.
7. Do not add original-name columns unless explicitly requested.
8. Avoid repeated merges; rebuild summaries cleanly.
9. State whether code changes a pandas DataFrame, DuckDB, raw files, or tracked source code.
10. Separate confirmed facts from historical observations and assumptions.
11. Diagnose failures before giving another command; never repeat a failed command unchanged.
12. Do not ask the user to retrieve context already documented or available in project files.
13. Never claim to have changed the user's local repository unless the file was actually written there.

## 11. Verify when resuming

Verify only what is relevant to the task:
- Current repository tree and `src/paths.py`.
- DuckDB connection setup and read/write mode.
- Current database table inventory.
- Actual columns and row count of live `matches_derived`.
- Whether `matches_derived` has since been saved successfully.
- Whether unique names in `team_1` and `team_2` match the 15-franchise standard.

Do not rerun ingestion or rebuild the database for a focused notebook question.


## 12. Strict engineering and coding standards

These standards apply to notebooks, Python modules, SQL, data pipelines, and the future Streamlit application. Apply them pragmatically: use professional engineering discipline without introducing unnecessary complexity or abstractions.

### 12.1 Readability and clean code

- Prefer clear, descriptive names for variables, functions, classes, modules, tables, and columns.
- Follow PEP 8 for Python formatting and use consistent naming conventions.
- Keep functions focused: one clear responsibility per function.
- Avoid duplicated logic. Put reusable transformations in appropriate modules rather than copying them across notebooks, scripts, and the dashboard.
- Avoid giant functions, deeply nested conditionals, unexplained one-liners, magic numbers, and unnecessary cleverness.
- Use constants or configuration for values that may change.
- Remove dead code, unused imports, commented-out experiments, and temporary debugging statements before considering work complete.
- Do not add abstractions, classes, frameworks, or dependencies unless they solve a real problem.
- Prefer explicit, maintainable code over overly compact code.

### 12.2 Comments and documentation

- Write comments that explain **why** a non-obvious decision exists, not comments that merely repeat what the next line says.
- Document domain-specific assumptions, data-quality decisions, business rules, edge cases, and non-obvious transformations.
- Every reusable function should have a docstring describing its purpose, parameters, return value, and important exceptions or side effects.
- Add type hints to reusable functions and public interfaces where they improve clarity.
- Keep README documentation accurate: project purpose, setup, environment, data acquisition, commands, project structure, and how to run the application.
- Maintain a data dictionary for important datasets and derived tables, including column names, meanings, data types, keys, and transformation rules.
- Document data lineage: source → ingestion → transformation → persisted table → application/report.
- Update documentation in the same change as the code or schema change. Do not leave documentation until much later.
- Notebooks should have Markdown sections explaining the question, method, important findings, and decisions. Keep exploratory narrative separate from reusable production logic.
- Do not over-comment obvious code. Comments should add information.

### 12.3 Project structure and separation of concerns

- Keep a clear separation between ingestion, transformation, validation, database access, analysis, and presentation.
- Keep reusable application logic in `src/`; notebooks are for exploration, explanation, and prototyping.
- Keep scripts thin: they should orchestrate reusable functions rather than contain duplicated business logic.
- Keep Streamlit focused on presentation and user interaction. It should query prepared data rather than parse all raw JSON or perform expensive transformations on every page rerun.
- Centralise paths and configuration. Do not scatter absolute paths or duplicate configuration values.
- Keep raw data, intermediate data, processed data, notebooks, reports, scripts, tests, and source code in clearly named locations.
- Do not move or rename established project files without checking references and explaining the impact.
- Avoid circular imports and hidden dependencies between modules.

### 12.4 System design principles

- Design around clear responsibilities and stable interfaces.
- Preserve a single source of truth for raw data.
- Make data lineage and ownership explicit: know which component creates, updates, and consumes each table or file.
- Separate raw, cleaned, and analytical/derived layers. Never silently overwrite raw source data with transformed data.
- Make pipelines idempotent where practical: rerunning them should not create duplicates or corrupt state.
- Make refreshes change-aware. Detect added, modified, and removed source records; avoid expensive full rebuilds when no source data changed.
- Use stable primary keys and enforce uniqueness where appropriate.
- Make database writes transactional where supported. A failed operation should not leave a partially updated dataset.
- Design for recoverability: preserve source data, make rebuilds possible, and document how to recover from a failed refresh.
- Avoid premature optimisation and distributed-system complexity. Start with the simplest design that meets the actual workload, then measure before optimising.
- Prefer explicit configuration and dependency injection over hidden global state when building reusable modules.
- Keep interfaces predictable and minimise coupling between components.

### 12.5 Data engineering and analytical quality

- Validate source data before transformation: schema, required fields, data types, keys, duplicates, and unexpected values.
- Validate transformed data after each important stage: row counts, uniqueness, nulls, ranges, relationships, and reconciliation against source counts.
- Do not silently drop rows, fill nulls, coerce invalid values, or change categories. Record the reason and obtain user approval for domain decisions.
- Preserve source identifiers and enough lineage to trace a derived record back to its source.
- Treat missing, zero, tie, no-result, and not-applicable as distinct concepts where the domain requires it.
- Make metric definitions explicit. Document denominators, exclusions, date conventions, and treatment of edge cases.
- Avoid data leakage in predictive modelling. Split data according to the real prediction scenario, especially where time is involved.
- Separate exploratory findings from validated conclusions. Do not present correlation or feature importance as proof of causation.
- Use reproducible transformations and fixed random seeds where randomness affects results.
- Record relevant dataset versions, source hashes, transformation versions, and run timestamps for refreshable pipelines.

### 12.6 Database and SQL standards

- Use parameterised queries for dynamic values; do not build SQL by unsafe string concatenation.
- Use explicit column lists for important inserts and data transfers rather than relying on implicit column order.
- Define primary keys, uniqueness, nullability, and relationships intentionally.
- Use transactions for multi-step writes.
- Avoid `SELECT *` in durable application queries and reusable data-access code. It is acceptable for quick notebook inspection.
- Use clear, consistent table and column naming.
- Do not drop, truncate, replace, or migrate tables without checking dependencies and obtaining approval when the change is destructive.
- Make schema changes deliberate, documented, and testable.
- Verify writes by querying the resulting table and checking expected row counts and key constraints.

### 12.7 Testing and quality assurance

- Add tests for reusable transformations and important business rules.
- Test normal cases, edge cases, empty inputs, nulls, duplicates, and invalid data.
- Test idempotency: running the same pipeline twice with unchanged inputs should produce the same result without duplicate records.
- Test incremental refresh behaviour for new, modified, and removed source records.
- Test database writes and rollback/error handling where applicable.
- Use small fixtures or representative samples for fast unit tests; keep separate checks for the full dataset.
- Run relevant tests and basic validation after changes. Report what was and was not tested.
- Do not claim code is tested merely because it was written or appears logically correct.

### 12.8 Error handling, logging, and observability

- Fail clearly when required inputs, files, tables, columns, or configuration are missing.
- Do not silently swallow exceptions or use broad `except Exception` without a justified recovery strategy.
- Raise errors with useful context while preserving the original exception where appropriate.
- Use Python's `logging` module in reusable scripts and pipelines rather than relying on scattered `print()` statements.
- Log meaningful run information: operation, source counts, inserted/updated/deleted/skipped counts, duration, and failures.
- Avoid logging secrets, credentials, or sensitive information.
- Make pipeline outcomes observable and auditable.

### 12.9 Security and configuration

- Never commit API keys, passwords, access tokens, private credentials, or local secrets.
- Use environment variables or an appropriate local configuration mechanism for secrets.
- Keep `.env`, local databases, large raw datasets, caches, and machine-specific files out of Git when appropriate; verify `.gitignore` before changing it.
- Validate external inputs and file paths.
- Use least-privilege access where supported.
- Do not expose database internals, credentials, or sensitive file paths in application error messages.

### 12.10 Git and change management

- Make focused changes with a clear purpose; avoid mixing unrelated refactors with feature work.
- Review the diff before committing.
- Use meaningful commit messages describing the change.
- Do not commit generated databases, raw archives, temporary exports, notebook checkpoints, or environment folders unless explicitly intended.
- Update tests and documentation alongside code changes.
- Never overwrite the user's work or discard local data as a shortcut.
- Before a potentially destructive change, explain exactly what will be changed and what will remain untouched.

### 12.11 Streamlit and application quality

- Keep data preparation outside Streamlit page execution wherever possible.
- Avoid reloading and reparsing the full dataset on every rerun.
- Use caching only for suitable read/query operations, with clear invalidation when underlying data changes.
- Separate data access, business logic, and UI code.
- Validate filters and user inputs.
- Show clear loading, empty, and error states.
- Keep metric definitions and filters consistent across pages.
- Do not hide data-quality limitations behind polished charts.
- Build the smallest useful interface first; add features only when they serve a defined user need.

### 12.12 Definition of done

A change is not complete merely because the code runs once. Before calling it complete, check the relevant items:

1. The requested behaviour is implemented and matches the user's stated requirements.
2. Existing project conventions and architecture are respected.
3. No raw data or unrelated tables/files were changed.
4. Edge cases and data-quality implications have been considered.
5. Relevant tests or validation checks have been run, and their results are reported.
6. Documentation, comments, and data dictionary are updated where needed.
7. The diff contains only intended changes.
8. The user is told exactly what changed, what did not change, and any remaining limitations.

---

## 13. Working rule for applying these standards

Use professional best practices as a quality bar, not as an excuse to over-engineer. If a best practice conflicts with the user's explicit project decision, explain the trade-off and ask before changing the decision. Do not silently impose a new architecture.


# NON-NEGOTIABLE WORKING RULES — TAKE PRECEDENCE OVER ALL OLDER SECTIONS

These rules are mandatory. If any older instruction in this file conflicts with this section, this section wins.

## GitHub is the single source of truth

1. The GitHub repository `Tabish-khan-DA/IPL-Data-Analytics`, branch `main`, is the authoritative source for all project source code, configuration, documentation, tests, and project structure.
2. The user's laptop is an inspection and execution environment only. The user does not want to edit project source files manually on the laptop.
3. The assistant must make requested source-code, documentation, configuration, and structural changes directly in GitHub using the connected GitHub tools. Do not ask the user to manually create, edit, copy, or patch project files locally.
4. The normal workflow is: inspect the current GitHub state → make the requested change on GitHub `main` → verify the resulting GitHub files/commit → give the user the exact `git pull` and any required run/test command → the user pulls and inspects/runs locally → the user reports results → continue with the next requested change.
5. Never tell the user to push local source changes as part of the normal workflow. Never treat the laptop copy as the source of truth.
6. Do not make unrequested GitHub changes. Do not change branch strategy, introduce branches/stashes/backups, or add Git ceremony unless the user explicitly asks.
7. Before every GitHub change, inspect the current file/tree and relevant dependencies on `main`. After every change, verify the new file content and commit result. Report precisely what changed.
8. Never claim that a GitHub change has also changed the user's local files. The user must pull to receive GitHub changes.
9. Do not ask the user to repeat project paths, repository details, architecture decisions, or workflow rules already recorded here or available in the conversation.

## User's laptop workflow

1. The user pulls the GitHub changes onto the laptop and inspects/runs them.
2. Give only the commands needed for the immediate task. Keep commands short, ordered, and copy-paste ready.
3. Do not ask the user to edit code locally. If a correction is needed, make it in GitHub.
4. Do not recommend destructive local Git commands or deletion of local data unless the user explicitly requests it and the exact impact has been explained and approved.
5. Do not assume a local command succeeded. Wait for and inspect the user's actual output.

## Project reset and retained scope

The user has explicitly decided to restart the IPL analytics implementation.

Retain:
- The existing maintainable project architecture and folder responsibilities.
- The existing Streamlit interface's visual design, layout, navigation, and reusable UI components, as explicitly selected by the user.
- The established file/folder locations and centralised path configuration, unless the user approves a change.
- The system-design quality of the repository: modularity, separation of concerns, maintainability, testability, documentation, and clear data lineage.

Remove or retire old implementation/data work when performing the reset:
- Old Cricsheet ingestion and download logic.
- Old source/API-specific ingestion and transformation code.
- Old raw/processed databases and derived datasets from the previous implementation.
- Old cleaning, feature engineering, and analysis outputs that belong to the previous implementation.
- Old pipelines and tests that are coupled to the retired data source.

Do not delete the retained Streamlit UI, its styling, shared components, or the agreed folder architecture. Do not start destructive repository-wide deletion until the exact retained Streamlit interface files have been identified and the proposed deletion set has been checked against this rule.

## New authoritative cricket data source

1. The project will use the Sportradar Cricket API as its new external cricket data provider.
2. Cricsheet and any previously used cricket data API/source are retired for the new implementation unless the user explicitly reauthorises them.
3. Do not invent Sportradar endpoints, response fields, coverage, historical availability, rate limits, or subscription entitlements. Verify these against the user's actual Sportradar product documentation and account access before implementation.
4. Keep API credentials out of Git. Read secrets from environment variables or local secret configuration; document the required variable names without exposing values.
5. Preserve the provider's complete available response payloads in the raw ingestion layer before creating curated analytical tables. Do not prematurely flatten responses or omit fields. Store request/response metadata and source identifiers needed for lineage, subject to provider terms and practical storage constraints.
6. Before ingestion, document the endpoints, competitions/seasons, match coverage, fields, pagination, rate limits, update cadence, and historical availability that the user's Sportradar subscription actually supports.
7. Never describe the new dataset as complete until completeness has been tested against the competitions, seasons, endpoints, and coverage actually available to the account.
8. Keep raw provider data immutable. Cleaning and analytical transformations must create separate derived layers and must be documented.

## Mandatory comments, documentation, and validation

1. Every new or modified source file must include appropriate module-level documentation explaining its responsibility.
2. Every reusable function and class must have a useful docstring describing purpose, parameters, return values, side effects, and relevant exceptions.
3. Add comments for non-obvious logic, API quirks, data assumptions, edge cases, transformations, and design decisions. Comments must explain why, not merely restate the code.
4. Document every ingestion endpoint and its response structure; document every persisted table and important column in a data dictionary/schema reference.
5. Maintain architecture documentation, data-flow/lineage documentation, setup instructions, environment-variable instructions, and exact run commands.
6. Update documentation in the same GitHub change as the implementation it describes.
7. Add tests for ingestion, parsing, validation, transformations, database writes, and failure cases as those components are introduced.
8. Never claim a feature, test, ingestion run, or dataset is complete unless the relevant command/output or verification supports that claim.
9. At each stage, report what was implemented, what was verified, what remains unverified, and the exact command the user should run after pulling.
