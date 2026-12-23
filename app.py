"""IPL Intelligence Streamlit application."""

import streamlit as st

from src.paths import PROCESSED_DATABASE_PATH
from streamlit_app.services.data_access import query
from views import match_analysis, overview


st.set_page_config(
    page_title="IPL Intelligence",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #f4f6f8; }
    .block-container { max-width: 1500px; padding-top: 2rem; }
    h1, h2, h3 { letter-spacing: -0.025em; }
    [data-testid="stMetric"] {
        background: white;
        border: 1px solid #e6eaf0;
        border-radius: 12px;
        padding: 16px;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid #e6eaf0;
        border-radius: 10px;
        overflow: hidden;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if not PROCESSED_DATABASE_PATH.exists():
    st.error(
        "The processed DuckDB database does not exist yet. "
        "Run python -m scripts.create_processed_database from the project root."
    )
    st.stop()

try:
    query(
        """
        SELECT
            match_id,
            team_1,
            team_2,
            match_date,
            season,
            venue,
            city,
            match_winner
        FROM matches
        LIMIT 0
        """
    )
except Exception as exc:
    st.error(
        "The processed database is missing the expected matches table or "
        "its required columns. Run the processed-database creation script."
    )
    st.exception(exc)
    st.stop()

with st.sidebar:
    st.title("🏏 IPL Intelligence")
    st.caption("Match data explorer")
    selected_page = st.radio(
        "Navigation",
        ["Overview", "Match Analysis"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Data source")
    st.code("data/processed/ipl_processed.duckdb", language=None)
    st.caption("Table: matches")

if selected_page == "Overview":
    overview.render()
else:
    match_analysis.render()
