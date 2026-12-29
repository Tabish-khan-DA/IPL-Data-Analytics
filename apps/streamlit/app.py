"""Main entry point for the IPL Streamlit analytics application."""
import streamlit as st

from src.paths import PROJECT_ROOT  # Importing the shared module establishes the canonical root.

from apps.streamlit.pages import overview, teams, players, head_to_head, match_analysis

st.set_page_config(
    page_title="IPL Analytics",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("🏏 IPL Analytics")
st.sidebar.caption("Cricsheet-powered analysis")

# Each page gets an explicit, unique URL path. The page functions share the
# name "render", so relying on Streamlit's inferred paths causes collisions.
navigation = st.navigation(
    [
        st.Page(overview.render, title="Overview", url_path="overview", default=True),
        st.Page(teams.render, title="Teams", url_path="teams"),
        st.Page(players.render, title="Players", url_path="players"),
        st.Page(head_to_head.render, title="Team vs Team", url_path="team-vs-team"),
        st.Page(match_analysis.render, title="Match Analysis", url_path="match-analysis"),
    ],
    position="sidebar",
)
navigation.run()
