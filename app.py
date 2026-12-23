"""IPL Intelligence Streamlit presentation entry point.

The interface is intentionally data-free during the project reset. New data
services and analytical features will be connected in later, documented steps.
"""
import streamlit as st

from components.sidebar import configure_page, render_navigation
from views import overview, player_analysis, team_analysis


def main() -> None:
    """Render the retained application shell and the selected empty workspace."""
    configure_page()
    selected_page = render_navigation()
    pages = {
        "Overview": overview.render,
        "Team Analysis": team_analysis.render,
        "Player Analysis": player_analysis.render,
    }
    pages[selected_page]()


if __name__ == "__main__":
    main()
