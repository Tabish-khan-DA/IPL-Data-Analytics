# IPL Data Analytics

An end-to-end IPL analytics project using Cricsheet ball-by-ball JSON, Python, DuckDB, SQL and Streamlit.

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
python -m streamlit run app.py
```

The first launch installs the validated prebuilt DuckDB database from the project's GitHub Release. The database is built from the official Cricsheet IPL JSON archive; raw source files and the local database are not committed.

## Architecture

- `app.py`: Streamlit configuration entry point and page routing.
- `components/`: shared sidebar/bootstrap, charts, KPI cards and page layout.
- `views/`: overview, team and player page presentation.
- `queries/`: domain SQL modules. New SQL belongs here, not in view renderers.
- `database/`: DuckDB connection access.
- `src/paths.py`: canonical project paths.
- `src/ingestion/`: source download, change detection, ingestion and database installation.
- `src/database/`: DuckDB schema.
- `notebooks/`: staged analytical workflow.
- `reports/`: analytical outputs and figures.
- `tests/`: automated checks.

Source-specific work is isolated in ingestion. Excel, JSON or another source should not change downstream query and dashboard layers once loaded into DuckDB.

## Data source and attribution

Source: [Cricsheet IPL JSON archive](https://cricsheet.org/downloads/ipl_json.zip). Cricsheet coverage is not guaranteed to include every IPL match. Attribution: Cricsheet, Open Data Commons Attribution License (ODC-By).

## Tests and metric interpretation

Run `python -m pytest -q`. Cricket metrics must respect legal-ball, extras and dismissal rules. Bowling leaderboards remain provisional until edge cases are fully validated.
