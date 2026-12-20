# IPL Data Analytics

An end-to-end IPL analytics project using Cricsheet ball-by-ball JSON, Python, DuckDB, SQL and Streamlit. The repository is designed for a frictionless reviewer experience: the dashboard starts from a prebuilt DuckDB database published as a GitHub Release asset.

## Quick start

Requirements: Python 3.11 or newer.

```bash
git clone https://github.com/Tabish-khan-DA/IPL-Data-Analytics.git
cd IPL-Data-Analytics
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app/app.py
```

On first launch, the app downloads and validates the prebuilt DuckDB database from the repository's GitHub Release. It does not download and process every match on the reviewer's computer. Subsequent launches open the local database directly.

## Prebuilt database publishing

The workflow at `.github/workflows/publish-database.yml` builds the DuckDB database from the official Cricsheet IPL JSON archive and publishes `ipl.duckdb.zip` to the fixed `prebuilt-db` GitHub Release. It runs manually through GitHub Actions or automatically when relevant source, dependency, or workflow files change on `main`.

The app installs the published asset from:
`https://github.com/Tabish-khan-DA/IPL-Data-Analytics/releases/download/prebuilt-db/ipl.duckdb.zip`

The generated database is not committed to Git. The release asset is versioned separately from the source repository so the clone remains lightweight.

## Analytical scope

The database captures match and season context, teams, tosses, innings, delivery-by-delivery runs, extras, wickets, dismissal types, fielders, players, officials and player-of-the-match records. The dashboard currently provides season volume, team wins, batting run summaries and dismissal distributions. The normalized database is intended to support deeper batting, bowling, venue, innings and match-up analysis.

## Data source and attribution

Source: official Cricsheet IPL JSON archive, https://cricsheet.org/downloads/ipl_json.zip. Cricsheet makes a subset of cricket match data available and withholds some matches; this project therefore describes coverage as the Cricsheet IPL dataset, not guaranteed complete coverage of every IPL match.

Data attribution: Cricsheet, Open Data Commons Attribution License (ODC-By). See https://cricsheet.org/ and https://opendatacommons.org/licenses/by/1-0/.

## Architecture

- `src/ingestion`: download, inspect, hash and ingest Cricsheet JSON; install the prebuilt database.
- `src/database`: DuckDB connection factory and relational schema.
- `src/analysis`: reusable analytical functions.
- `scripts/build_prebuilt_database.py`: maintainer build used by GitHub Actions.
- `streamlit_app`: dashboard and refresh interface.
- `notebooks`: exploratory analysis and research.
- `tests`: automated checks.
- `tableau/documentation`: Tableau connection and refresh guidance.

## Refresh and idempotency

The app's sidebar refresh downloads the latest Cricsheet archive and checks each match file's SHA-256 checksum. Unchanged matches are skipped; new and changed matches are ingested; removed matches are deleted. A changed match is replaced inside a DuckDB transaction to avoid duplicate child rows and partial match updates.

A Streamlit refresh updates the local DuckDB file but does not automatically refresh a Tableau extract. Refresh a Tableau extract separately, or use a supported live connection. See `tableau/documentation/README.md`.

## Tests

Run from the repository root:
```bash
python -m pytest -q
```

Tests use synthetic data and should not require the full Cricsheet archive.

## Interpretation notes and limitations

- Cricsheet's available archive is the boundary of source coverage.
- Player names are source labels; spelling and identity reconciliation across seasons may be needed for career-level analysis.
- Strike-rate ball definitions, bowling legal deliveries, credited wickets, batting dismissals and economy must follow cricket scoring rules. Do not publish derived bowling leaderboards until legal-ball and runs-conceded rules have been validated.
- The current dashboard is a first analytical foundation, not a claim that every possible cricket metric is already implemented.
- Validate metric definitions and edge cases such as wides, no-balls, byes, leg-byes, penalty runs, run-outs, retired hurt, obstructing the field and super overs before drawing conclusions.
