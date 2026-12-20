from pathlib import Path
import duckdb
from src.config import DATABASE_PATH

def get_connection(read_only=False,database_path=DATABASE_PATH):
    path=Path(database_path)
    if str(path)==':memory:': return duckdb.connect(':memory:')
    if read_only and not path.exists(): raise FileNotFoundError(path)
    if not read_only: path.parent.mkdir(parents=True,exist_ok=True)
    return duckdb.connect(str(path),read_only=read_only)
