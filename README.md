# IPL Data Analytics

An end-to-end IPL analytics project using Cricsheet match JSON, Python, Pandas, DuckDB, SQL and Streamlit.

## Data workflow

```text
Cricsheet JSON
    |
    v
Raw DuckDB (data/database/ipl.duckdb)
    |  Original source data and the curated matches_derived table
    v
Initial processed-database copy
    |
    v
Processed DuckDB (data/processed/ipl_processed.duckdb)
    |  Curated application tables; currently matches
    v
Streamlit
    |  Reads only from the processed DuckDB database
    +-- Overview
    +-- Match Analysis
```

Raw data remains the source of truth. Streamlit must not read from the raw database or perform raw JSON transformations.

## Quick start

```bash
git clone https://github.com/Tabish-khan-DA/IPL-Data-Analytics.git
cd IPL-Data-Analytics
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create the initial processed database from the existing matches_derived table in raw DuckDB:

```bash
python -m scripts.create_processed_database
```

Launch the dashboard:

```bash
python -m streamlit run app.py
```

## Current Streamlit pages

- **Overview**: match counts, seasons, franchises, venues, result distribution and latest matches.
- **Match Analysis**: filter match records by season, franchise, venue and result; inspect an individual match.

Both pages read only the matches table in data/processed/ipl_processed.duckdb.

## Project paths

- src/paths.py: canonical project paths.
- data/database/ipl.duckdb: local raw/source database (not committed).
- data/processed/ipl_processed.duckdb: local processed database (not committed).
- scripts/create_processed_database.py: one-time initial copy of matches_derived to processed table matches.
- streamlit_app/services/data_access.py: read-only processed-database query service.
- views/: Streamlit page modules.
- components/: reusable presentation components.
- notebooks/: data inspection, quality assessment and prototyping.
- tests/: automated tests.

The processed-database creation script refuses to overwrite an existing matches table. Inspect an existing table before deciding whether it should be replaced.
