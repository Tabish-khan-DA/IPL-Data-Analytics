"""Main entry point for the IPL Streamlit analytics application.

Run from the repository root with:
    streamlit run apps/streamlit/app.py
"""
from pathlib import Path
import sys

import streamlit as st

# Add the repository root so the app can import its own page and service modules.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from apps.streamlit.pages import overview, teams, players, head_to_head, match_analysis

st.set_page_config(
    page_title="IPL Analytics",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("🏏 IPL Analytics")
st.sidebar.caption("Cricsheet-powered analysis")

page = st.sidebar.radio(
    "Explore",
    ["Overview", "Teams", "Players", "Team vs Team", "Match Analysis"],
    label_visibility="collapsed",
)

# Keep navigation in one Streamlit application; each section owns its page rendering.
pages = {
    "Overview": overview.render,
    "Teams": teams.render,
    "Players": players.render,
    "Team vs Team": head_to_head.render,
    "Match Analysis": match_analysis.render,
}
pages[page]()
