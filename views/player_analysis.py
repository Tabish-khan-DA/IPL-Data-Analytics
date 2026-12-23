"""Player analysis workspace presentation placeholder.

No legacy database, query, or analytics logic is retained in this page.
"""
import streamlit as st


def render() -> None:
    """Render the empty player analysis workspace."""
    st.markdown("<div class='eyebrow'>PLAYER WORKSPACE</div>", unsafe_allow_html=True)
    st.title("Player Analysis")
    st.markdown(
        "<div class='deck'>Player-level analysis will be added after the new data source is established.</div>",
        unsafe_allow_html=True,
    )
    st.info("Awaiting the new Sportradar data layer.")
