# IPL Data Analytics

An end-to-end IPL analytics project using Cricsheet ball-by-ball JSON, Python, DuckDB, SQL and Streamlit. It is designed to run locally after cloning, download source data automatically, build a local analytical database and refresh that database when Cricsheet publishes changes.

## Analytical scope

The project captures match and season context, teams, tosses, innings, delivery-by-delivery runs, extras, wickets, dismissal types, fielders, players, officials and player-of-the-match records. The dashboard currently provides season volume, team wins, batting run summaries and dismissal distributions. The normalized database is intended to support deeper batting, bowling, venue, innings and match-up analysis.

## Data source and attribution

The source is the official Cricsheet IPL JSON archive: https://cricsheet.org/downloads/ipl_json.zip. Cricsheet makes a subset of cricket match data available and withholds some matches; therefore this project should be described as analysis of the Cricsheet IPL dataset, not guaranteed complete coverage of every IPL match.

Data attribution: Cricsheet, Open Data Commons Attribution License (ODC-By). See https://cricsheet.org/ and https://opendatacommons.org/licenses/by/1-0/.

## Quick start

Requirements: Python 3.11 or newer and an internet connection for the first data download.

Windows PowerShell:

    git clone https://github.com/Tabish-khan-DA/IPL-Data-Analytics.git
    cd IPL-Data-Analytics
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    streamlit run streamlit_app/app.py

The first launch automatically downloads and validates the IPL JSON archive, then builds data/database/ipl.duckdb. Keep the terminal open while ingestion runs. On subsequent launches the existing database is used. The sidebar refresh control checks Cricsheet again.

## Architecture

- src/ingestion: download, inspect, hash and ingest Cricsheet JSON.
- src/database: DuckDB connection factory and relational schema.
- src/analysis: reusable analytical functions.
- streamlit_app: dashboard and refresh interface.
- notebooks: exploratory analysis and research.
- tests: automated checks.
- tableau/documentation: Tableau connection and refresh guidance.

Raw archives, extracted raw data, logs and the generated DuckDB file are local runtime assets and are excluded from Git. They are recreated by the ingestion pipeline.

## Refresh and idempotency

The downloader writes to a temporary file, validates the ZIP and then replaces the local archive. Each JSON match file receives a SHA-256 checksum. Unchanged matches are skipped; new and changed matches are ingested; matches no longer present in the current archive are removed. A changed match is replaced inside a DuckDB transaction to avoid duplicate child rows and partial match updates.

## Tableau

The DuckDB file is the shared analytical data source for local Streamlit and Tableau workflows. Tableau connectivity depends on the installed Tableau version and compatible DuckDB connector/ODBC driver. A Streamlit refresh updates DuckDB but does not automatically refresh a Tableau extract. Refresh an extract separately, or use a supported live connection. See tableau/documentation/README.md.

## Tests

Run from the repository root:

    python -m pytest

Tests use small synthetic data and should not need the complete Cricsheet download.

## Interpretation notes and limitations

- Cricsheet's available archive is the boundary of source coverage.
- Player names are source labels; spelling and identity reconciliation across seasons may be needed for career-level analysis.
- Strike-rate ball definitions, bowling legal deliveries, credited wickets, batting dismissals and economy must follow cricket scoring rules. Do not publish derived bowling leaderboards until the legal-ball and runs-conceded rules have been fully validated.
- The current dashboard is a first analytical foundation, not a claim that every possible cricket metric is already implemented.
- Validate metric definitions and edge cases such as wides, no-balls, byes, leg-byes, penalty runs, run-outs, retired hurt, obstructing the field and super overs before drawing conclusions.
