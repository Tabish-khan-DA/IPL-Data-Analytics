# IPL Intelligence

A modular IPL analytics project being rebuilt around the Sportradar Cricket API.

## Current state

The repository has been reset. The retained Streamlit application is a presentation shell only: it preserves the established visual theme, navigation, reusable UI components, and workspace locations. Legacy Cricsheet ingestion, databases, notebooks, transformations, and analytics have been retired.

No Sportradar ingestion or analytical pipeline is currently implemented. The empty workspace states are intentional; they prevent the old data source or old schemas from being used accidentally.

## Run the interface

Create and activate your Python environment, install the dependencies, then run:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Repository layout

- `app.py`: Streamlit presentation entry point.
- `components/`: shared visual components, layout helpers, and theme/navigation.
- `views/`: page-level presentation workspaces.
- `src/ingestion/`: future Sportradar ingestion modules.
- `src/processing/`: future validation and transformation modules.
- `src/database/`: future persistence layer.
- `data/raw/`: reserved for immutable provider payloads; data is not committed.
- `data/processed/`: reserved for curated datasets; data is not committed.
- `notebooks/`: documented exploration and validation.
- `reports/`: generated analytical outputs.
- `tests/`: automated tests.

## Data provider

Sportradar Cricket API is the selected provider. Integration must wait until the actual account documentation, available endpoints, subscription coverage, historical access, and rate limits are verified. Store credentials outside Git using environment variables or local secret configuration.

## Engineering rules

See [AGENTS.md](AGENTS.md) for the mandatory GitHub-first workflow, architecture, documentation, security, and validation requirements.
