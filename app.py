"""IPL Intelligence Streamlit entry point, following the PwC project pattern."""
from components.sidebar import page
from views import overview, team_analysis, player_analysis

PAGE_ROUTES = {
    "Overview": overview.render,
    "Team Analysis": team_analysis.render,
    "Player Analysis": player_analysis.render,
}
PAGE_ROUTES[page]()

import streamlit as st
st.divider()
st.caption("IPL Intelligence · Built on Cricsheet ball-by-ball data · Metrics are scoped to the selected source coverage.")
