"""Central read-only DuckDB query service."""
import streamlit as st
from src.database.connection import get_connection

@st.cache_data(ttl=300, show_spinner=False)
def query(sql, params=None):
    connection = get_connection(read_only=True)
    try:
        return connection.execute(sql, params or []).df()
    finally:
        connection.close()
