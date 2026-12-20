from src.database.connection import get_connection
from src.database.schema import initialize_schema

def test_schema():
 c=get_connection(database_path=':memory:')
 try:
  initialize_schema(c); tables={r[0] for r in c.execute('SHOW TABLES').fetchall()}; assert {'matches','innings','deliveries','wickets'} <= tables
 finally: c.close()
