"""Reusable KPI row component."""
import streamlit as st
def metric_row(items):
    columns=st.columns(len(items))
    for column,(label,value,help_text) in zip(columns,items): column.metric(label,value,help=help_text)
