# IPL Data Analytics

A maintainable IPL cricket analytics project with two primary outputs:

1. **Streamlit application** — interactive analytical exploration.
2. **Tableau application** — governed BI dashboards and workbooks.

Both applications consume the same curated data and shared analytical definitions.

## Repository layout

| Path | Responsibility |
|---|---|
| `notebooks/` | Data exploration, profiling, cleaning, validation, and analysis. |
| `apps/streamlit/` | Streamlit application and UI-specific components. |
| `apps/tableau/` | Tableau workbooks, data sources, dashboards, and deployment material. |
| `connectors/cricsheet/` | Cricsheet archive download and source preservation. |
| `pipelines/ingestion/` | Download orchestration and raw DuckDB ingestion. |
| `data/raw/` | Cricsheet IPL JSON archive, extracted source files, four reference-register CSVs, manifests, and `raw_ipl.duckdb`. |
| `data/curated/` | Notebook-produced `curated_ipl.duckdb` for applications. |
| `database/` | Database connections, schemas, migrations, and queries. |
| `analytics/` | Shared metrics, calculations, and semantic definitions. |
| `config/` | Application and environment configuration. |
| `tests/` | Automated tests across platform components. |
| `docs/` | Architecture, data dictionary, data quality, and design decisions. |
| `scripts/` | Operational and maintenance scripts. |

## Data architecture

```text
Cricsheet IPL JSON archive
          |
          v
      data/raw/
      - Original ZIP and every extracted archive member
      - Cricsheet Register CSVs: people, names, venues, venue_names
      - raw_ipl.duckdb
          - raw_matches: complete original JSON document per match
          - raw_match_*: match metadata, dates, teams, players,
            officials, registry IDs, event, outcome, toss, and missing data
          - raw_innings_*: innings, targets, penalty runs, powerplays,
            absent-hurt players, and miscounted overs
          - raw_overs and raw_deliveries
          - raw_delivery_*: extras, reviews, and replacements
          - raw_wickets and raw_wicket_fielders
          - raw_cricsheet_people_registry and person-name variants
          - raw_cricsheet_venue_registry and venue-name variants
          |
          | Inspect and clean one source table at a time in notebooks
          v
     data/curated/
     - curated_ipl.duckdb
          |
          v
   Streamlit and Tableau
```

There are only two data stages: **raw** and **curated**. No staging or cleaned database is used.

### Raw data preservation

The original Cricsheet ZIP, all extracted source files, and the complete JSON document for every match are preserved. The `raw_matches.raw_json` column is the lossless source record.

The raw DuckDB also exposes the documented Cricsheet JSON sections as separate `raw_*` tables. These are source-preserving extractions, not cleaned analytical tables. They include match metadata and information; dates, teams, players, officials and registry identifiers; events, tosses and outcomes; innings and overs; every delivery and its run details; extras; reviews; replacements; wickets and fielders; and optional innings-level sections such as targets, powerplays, penalty runs, absent-hurt players, and miscounted overs.

Parent records retain their complete JSON section (for example, `info_json`, `innings_json`, `over_json`, and `delivery_json`). This keeps optional and future source fields available even when a dedicated typed column has not yet been added.

The `raw_ingestion_state` table records the source checksum and extraction schema version. This allows an existing JSON-only raw database to be backfilled into the source-section tables without downloading the archive again, when the local archive cache is valid.

### Cricsheet reference registers

In addition to the IPL JSON archive, Cricsheet publishes a separate Register containing four CSV files: \`people.csv\`, \`names.csv\`, \`venues.csv\`, and \`venue_names.csv\`. The people register contains Cricsheet IDs and external identifiers for players and officials; the names file contains alternate person names; the venue register contains venue identifiers; and the venue-names file contains alternate venue names.

The four original CSVs are preserved under \`data/raw/register/\`. Their rows are loaded into \`raw_cricsheet_people_registry\`, \`raw_cricsheet_person_name_variants\`, \`raw_cricsheet_venue_registry\`, and \`raw_cricsheet_venue_name_variants\`. Full source rows are retained as JSON so added register columns are not discarded. The register covers Cricsheet's wider people and venue reference data, not only IPL participants; use Cricsheet identifiers from match JSON to join the relevant records.

### Curated data

Notebook work reads the raw database, inspects one table at a time, and applies documented cleaning and validation decisions. Approved analysis-ready tables are written to `data/curated/curated_ipl.duckdb`. Streamlit and Tableau read from the curated database, not directly from the original JSON files.

## GitHub repository completeness (mandatory)

**Everything belonging to this project must be stored in GitHub. Nothing is intentionally ignored or kept local-only.** This includes source code, notebooks, tests, documentation, raw and curated DuckDB databases, database backups, source archives, datasets, manifests, and generated project deliverables. The repository `.gitignore` intentionally contains no exclusion patterns. After creating or changing a file, verify it appears in `git status`, commit and push it, and confirm it is visible on GitHub `main`. Never assume that a file visible in a local editor has been uploaded. If GitHub's file-size limits or a legal/licensing restriction prevents direct storage, document the exact limitation and agree on a visible alternative; do not silently exclude the file.

## Setup

Create or activate your Conda environment, then install the project dependency:

```bash
pip install -r requirements.txt
```

Run from the repository root:

```bash
python -m pipelines.ingestion.ingest
```

The command reuses valid local caches for both the Cricsheet IPL JSON archive and the four Cricsheet Register CSVs. If either cache is missing or invalid, it downloads and validates only the affected source files. It then creates or updates `data/raw/raw_ipl.duckdb`.

On the first run, source match documents, all available JSON sections, and the Cricsheet reference registers are loaded. On later runs, unchanged files are skipped. New match files are inserted, changed source revisions are updated, changed register CSVs are reloaded, and an older JSON-only raw database is backfilled into the `raw_*` tables once. The loader does not clean, filter, or remove fields from source records.

Use `--force` only when you explicitly want to fetch a fresh copy of the Cricsheet archive before loading:

```bash
python -m pipelines.ingestion.ingest --force
```

The downloader uses Python's standard library. DuckDB is installed through `requirements.txt`. Retain Cricsheet's licence notice and provide the attribution required by the Open Data Commons Attribution License. The IPL archive contains all IPL match files currently published by Cricsheet; this may not represent every IPL match ever played.

## Streamlit application

The Streamlit application is a single app with sidebar navigation for Overview, Teams, Players, Team vs Team, and Match Analysis. It reads from the curated DuckDB database only.

From the repository root, install dependencies and launch the app:

```bash
pip install -r requirements.txt
streamlit run apps/streamlit/app.py
```

The curated database must exist at `data/curated/curated_ipl.duckdb`. The Teams page combines the approved historical franchise-name variants for display and calculates wins, losses, ties, no-results, and win percentage. Player, head-to-head, and match-analysis sections are navigation-ready placeholders; their metrics will be added after their definitions are validated.
