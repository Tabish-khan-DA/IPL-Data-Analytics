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
| `connectors/sportradar/` | Sportradar API integration boundary. |
| `pipelines/` | Ingestion, transformation, and orchestration. |
| `data/` | Raw, staging, cleaned, and curated data stages. |
| `database/` | Database connections, schemas, migrations, and queries. |
| `analytics/` | Shared metrics, calculations, and semantic definitions. |
| `config/` | Application and environment configuration. |
| `tests/` | Automated tests across platform components. |
| `docs/` | Architecture, data dictionary, data quality, and design decisions. |
| `scripts/` | Operational and maintenance scripts. |

## Data flow

Sportradar API → connector → ingestion/transformation pipelines → governed data and database → shared analytics definitions → Streamlit and Tableau.

The `notebooks/` directory is a separate exploratory workspace. Cleaning decisions must be based on inspection of the actual data and documented rationale. Validated repeatable logic can later be promoted into tested pipelines.

## Current status

This commit establishes the repository structure and project rules only. It does not implement API ingestion, data cleaning, analytics, or either application.

See [AGENTS.md](AGENTS.md) for non-negotiable project instructions.
