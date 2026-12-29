"""Player analysis page."""
import streamlit as st


def render() -> None:
    """Show the player-analysis section placeholder."""
    st.title("Player Analysis")
    st.info(
        "Player analysis is the next section to build. The curated database "
        "already contains player, delivery and wicket-level data; batting and "
        "bowling metric definitions will be validated before adding rankings."
    )
