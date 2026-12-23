"""Streamlit application entry point and workspace router."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit_app.common import page
from streamlit_app.pages import overview, team_analysis, player_analysis

PAGE_ROUTES = {
    "Overview": overview.render,
    "Team Analysis": team_analysis.render,
    "Player Analysis": player_analysis.render,
}
PAGE_ROUTES[page]()

import streamlit as st
st.divider()
st.caption("IPL Intelligence · Built on Cricsheet ball-by-ball data · Metrics are scoped to the selected source coverage.")
