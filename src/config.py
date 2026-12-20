from pathlib import Path
PROJECT_ROOT=Path(__file__).resolve().parents[1]
DATA_DIR=PROJECT_ROOT/'data'
RAW_DIR=DATA_DIR/'raw'/'cricsheet'
DATABASE_DIR=DATA_DIR/'database'
DATABASE_PATH=DATABASE_DIR/'ipl.duckdb'
CRICSHEET_URL='https://cricsheet.org/downloads/ipl_json.zip'
