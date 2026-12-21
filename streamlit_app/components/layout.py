"""Reusable page heading component."""
import streamlit as st
def page_header(kicker,title,deck):
    st.markdown(f"<div class='eyebrow'>{kicker}</div>",unsafe_allow_html=True)
    st.title(title)
    st.markdown(f"<div class='deck'>{deck}</div>",unsafe_allow_html=True)
    st.markdown("<hr style='margin:.8rem 0 1.2rem;border:0;border-top:1px solid var(--line)'>",unsafe_allow_html=True)
