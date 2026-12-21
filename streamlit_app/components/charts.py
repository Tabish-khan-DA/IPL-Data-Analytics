"""Shared Plotly chart rendering component."""
import streamlit as st
PLOT = dict(template="plotly_white",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(family="DM Sans",color="#65758a",size=12),margin=dict(l=16,r=16,t=42,b=16),hoverlabel=dict(bgcolor="#ffffff",font_color="#172538"),xaxis=dict(gridcolor="#edf1f5",zerolinecolor="#dfe5e9",linecolor="#dfe5e9"),yaxis=dict(gridcolor="#edf1f5",zerolinecolor="#dfe5e9",linecolor="#dfe5e9"))
def chart(fig,height=340):
    fig.update_layout(**PLOT,height=height)
    st.plotly_chart(fig,use_container_width=True)
