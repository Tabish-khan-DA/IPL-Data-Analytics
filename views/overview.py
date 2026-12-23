"""Overview workspace presentation placeholder.

The former Cricsheet-backed metrics and charts have been retired. This page
keeps the workspace location and visual hierarchy for the new implementation.
"""
import streamlit as st


def render() -> None:
    """Render the empty overview workspace without reading legacy data."""
    st.markdown("<div class='eyebrow'>TOURNAMENT WORKSPACE</div>", unsafe_allow_html=True)
    st.title("Tournament Overview")
    st.markdown(
        "<div class='deck'>The new Sportradar-backed overview will be built here.</div>",
        unsafe_allow_html=True,
    )
    st.info("The previous data pipeline has been removed. No legacy dataset is connected.")
