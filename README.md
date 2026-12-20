# IPL Data Analytics

End-to-end IPL analytics using Cricsheet ball-by-ball JSON, Python, DuckDB, SQL and Streamlit. The project downloads its source data automatically, creates a local analytical database, and checks for changed match files during refresh.

## What we analyse
- Match and season trends, venues, cities and match outcomes.
- Team wins and toss decisions.
- Batter runs, balls, fours, sixes and strike rate.
- Delivery-level scoring, extras and dismissals.
- Bowling and innings analysis as validated metric definitions are added.

## Data source
Official Cricsheet IPL JSON archive: https://cricsheet.org/downloads/ipl_json.zip. Cricsheet withholds some match data, so this project covers the data made available by Cricsheet, not necessarily every IPL match. Data attribution: Cricsheet, Open Data Commons Attribution License (ODC-By), https://opendatacommons.org/licenses/by/1-0/.

## Run locally
Install Python 3.11+, clone this repository, then run:

    python -m venv .venv
    .venv\\Scripts\\activate
    python -m pip install -r requirements.txt
    streamlit run streamlit_app/app.py

On first launch use the Build database button. The archive and DuckDB file are local generated assets and are excluded from Git. Use Refresh Cricsheet data to check for new or changed matches.

## Architecture
- src/ingestion: archive download, SHA-256 change detection and transactional match replacement.
- src/database: DuckDB connection and normalized schema.
- src/analysis: reusable analytical calculations.
- streamlit_app: dashboard and refresh controls.
- notebooks: exploratory analysis; keep reusable logic in src.
- tableau/documentation: connection and refresh guidance.
- tests: automated checks.

A Streamlit refresh updates DuckDB; it does not automatically refresh Tableau extracts. Use a live connection where supported or refresh the extract separately. See tableau/documentation/README.md.

## Reproducibility and caveats
Raw data and generated database files are not committed. A fresh clone recreates them through the ingestion pipeline. Player identity is source-name based and may need reconciliation across seasons. Validate dismissal credit and legal-ball rules before publishing bowling leaderboards. Metric definitions should be documented alongside dashboards.
