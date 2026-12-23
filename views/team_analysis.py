"""Team analysis workspace presentation placeholder.

No legacy database, query, or analytics logic is retained in this page.
"""
import streamlit as st


def render() -> None:
    """Render the empty team analysis workspace."""
    st.markdown("<div class='eyebrow'>FRANCHISE WORKSPACE</div>", unsafe_allow_html=True)
    st.title("Team Analysis")
    st.markdown(
        "<div class='deck'>Team-level analysis will be added after the new data source is established.</div>",
        unsafe_allow_html=True,
    )
    st.info("Awaiting the new Sportradar data layer.")
