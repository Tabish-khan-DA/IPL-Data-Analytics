# IPL Data Analytics

An end-to-end IPL analytics project using Cricsheet ball-by-ball JSON, Python, Pandas, DuckDB, SQL and Streamlit.

## Data workflow

```text
Cricsheet JSON
    |
    v
Raw DuckDB (data/database/ipl.duckdb)
    |  Original source values; ingestion only
    v
Jupyter analysis and cleaning notebooks
    |  Inspect, validate, clean DataFrames
    v
Processed DuckDB (data/processed/ipl_processed.duckdb)
    |  Curated, standardised, incrementally refreshed
    v
Streamlit and downstream applications
```

**Raw is the source of truth.** Ingestion stores Cricsheet values without analytical corrections. Notebook analysis identifies data issues. Reusable cleaning functions apply approved corrections to DataFrames, and the processing layer writes those results into a separate processed database. Applications read only processed DuckDB.

## Quick start

```bash
git clone https://github.com/Tabish-khan-DA/IPL-Data-Analytics.git
cd IPL-Data-Analytics
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
```

Install or refresh raw source data and update the processed database:
```bash
python -m scripts.refresh_data
```

Launch the dashboard:
```bash
python -m streamlit run app.py
```

Run notebooks 01, 02 and 03 in order: notebook 01 downloads/ingests raw data only when the raw database is absent; notebook 03 builds or incrementally updates processed DuckDB. Streamlit refuses to start if the processed database has not been created and reads only processed data. The dashboard refresh button updates raw ingestion and then incrementally refreshes processed data using the approved cleaning functions.

## Project structure

- `src/paths.py`: portable paths for raw and processed files.
- `src/ingestion/`: download and incremental ingestion of original Cricsheet JSON into raw DuckDB.
- `src/database/`: raw DuckDB schema and connection factories.
- `notebooks/`: staged source inspection, quality assessment, cleaning, feature engineering and analysis.
- `src/processing/cleaning.py`: reusable Pandas cleaning functions shared by notebooks and processing.
- `src/processing/build_database.py`: incremental raw-to-processed transformation; raw database is attached read-only.
- `data/database/ipl.duckdb`: local raw database (not committed).
- `data/processed/ipl_processed.duckdb`: local curated database (not committed).
- `queries/`, `views/`, `components/`: Streamlit SQL and presentation layers.
- `tests/`: automated tests.

## Incremental workflow

Run `python -m scripts.refresh_data` after source updates. It first updates raw DuckDB from Cricsheet, then compares source hashes and updates only changed matches in processed DuckDB. Removed source matches are removed from processed tables. Cleaning rules are shared with the notebooks so an approved correction is applied consistently.

When the processing rules change, increment `PROCESSING_VERSION` in `src/processing/build_database.py` to trigger a full rebuild of the processed database. Raw data is never rewritten by this process.

## Data source and attribution

Source: [Cricsheet IPL JSON archive](https://cricsheet.org/downloads/ipl_json.zip). Cricsheet coverage may not include every IPL match. Attribution: Cricsheet, Open Data Commons Attribution License (ODC-By).

## Tests

Run `python -m pytest -q`. Cricket metrics must respect legal-ball, extras and dismissal rules.
