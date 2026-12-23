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
| `data/raw/` | Untouched Cricsheet source files and `raw_ipl.duckdb`. |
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
      - Original ZIP and extracted JSON
      - raw_ipl.duckdb (raw_matches table)
          |
          | Read and clean one table at a time in notebooks
          v
     data/curated/
     - curated_ipl.duckdb
          |
          v
   Streamlit and Tableau
```

There are only two data stages: **raw** and **curated**. No staging or cleaned database is used. The raw archive and raw JSON documents are preserved unchanged. Notebook work reads raw data, applies documented cleaning and validation decisions, and writes analysis-ready tables to the curated database.

## Setup

Create or activate your Conda environment, then install the project dependency:

```bash
pip install -r requirements.txt
```

Run from the repository root:

```bash
python -m pipelines.ingestion.ingest
```

The command downloads the Cricsheet IPL JSON archive when needed, preserves the ZIP and all extracted files under `data/raw/`, and creates or updates `data/raw/raw_ipl.duckdb`.

The raw database contains a `raw_matches` table. Each row stores one complete source JSON document in the `raw_json` column, together with its source filename and checksum. It does not flatten or clean match data.

On later runs, unchanged files are skipped; new or changed files are inserted or updated. Use `--force` to fetch a fresh archive before loading:

```bash
python -m pipelines.ingestion.ingest --force
```

Cleaning is intentionally not part of this command. It will be performed table by table in notebooks, with approved outputs written to `data/curated/curated_ipl.duckdb`. Streamlit and Tableau will read from the curated database.

The downloader uses Python's standard library. DuckDB is installed through `requirements.txt`. Retain Cricsheet's licence notice and provide the attribution required by the Open Data Commons Attribution License. The archive contains all IPL match files currently published by Cricsheet, not necessarily every IPL match ever played.
