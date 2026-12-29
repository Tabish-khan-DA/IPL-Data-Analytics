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
