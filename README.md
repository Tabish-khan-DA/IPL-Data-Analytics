# IPL Data Analytics

A maintainable IPL cricket analytics project with two primary outputs:

1. **Streamlit application** — interactive analytical exploration.
2. **Tableau application** — governed BI dashboards and workbooks.

Both applications are intended to consume the same curated data and shared analytical definitions.

## Repository layout

| Path | Responsibility |
|---|---|
| `notebooks/` | One workspace for data exploration, cleaning, validation, and experiments. |
| `apps/streamlit/` | Streamlit application and its UI-specific components. |
| `apps/tableau/` | Tableau workbooks, data sources, dashboards, and deployment material. |
| `connectors/cricsheet/` | Cricsheet archive download and source preservation. |
| `pipelines/` | Ingestion, transformation, and orchestration. |
| `data/` | Raw, staging, cleaned, and curated data stages. |
| `database/` | Database connections, schemas, migrations, and queries. |
| `analytics/` | Shared metrics, calculations, and semantic definitions. |
| `config/` | Application and environment configuration. |
| `tests/` | Automated tests across platform components. |
| `docs/` | Architecture, data dictionary, data quality, and design decisions. |
| `scripts/` | Operational and maintenance scripts. |

## Data flow

Cricsheet IPL JSON archive → Cricsheet connector → ingestion pipeline → preserved raw source files → validated data and database → shared analytics definitions → Streamlit and Tableau.

The `notebooks/` directory is a separate exploratory workspace. Cleaning decisions must be based on inspection of the actual data and documented rationale. Validated repeatable logic can later be promoted into tested pipelines.

## Current status

The repository now includes the Cricsheet IPL archive downloader and ingestion command. Data cleaning, database loading, shared analytics, and the Streamlit and Tableau applications are still to be implemented.

See [AGENTS.md](AGENTS.md) for non-negotiable project instructions.


## Downloading the IPL source data

The ingestion entry point downloads the complete Cricsheet IPL JSON archive and
preserves both the original ZIP and every file extracted from it under
data/raw/cricsheet/. JSON files are parsed only to validate them; their fields
and nested structures are not filtered or rewritten.

Run from the repository root:

```bash
python -m pipelines.ingestion.ingest
```

Use --force to download and validate a fresh copy:

```bash
python -m pipelines.ingestion.ingest --force
```

This download step uses Python's standard library. The manifest records the
source URL, download time, archive checksum, and extracted JSON file list.
Retain Cricsheet's licence notice and provide the attribution required by the
Open Data Commons Attribution License. The archive contains all IPL match files
currently published by Cricsheet, not necessarily every IPL match ever played.
See the official Cricsheet downloads page and JSON format documentation.
