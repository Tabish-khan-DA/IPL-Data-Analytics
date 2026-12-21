"""Shared Streamlit bootstrap, styling, global navigation and filters."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import DATABASE_PATH, PROCESSED_DATABASE_PATH
from src.database.connection import get_connection
from src.ingestion.prebuilt_database import install_prebuilt_database
from src.ingestion.refresh_database import refresh_database
from src.processing.build_database import build_processed_database

st.set_page_config(page_title="IPL Intelligence", page_icon="🏏", layout="wide", initial_sidebar_state="expanded")

# Editorial sports-analytics visual system: restrained ink, warm paper, and one IPL-inspired accent.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{
 --canvas:#dce5ee;--surface:#e8eef4;--surface-hi:#f5f8fb;--ink:#172538;--muted:#65758a;
 --line:rgba(255,255,255,.72);--accent:#315fe8;--accent-soft:#dce6ff;--teal:#20a7a0;
 --raised:8px 8px 18px rgba(112,130,151,.22),-8px -8px 18px rgba(255,255,255,.88);
 --raised-sm:4px 4px 10px rgba(112,130,151,.18),-4px -4px 10px rgba(255,255,255,.82);
 --inset:inset 3px 3px 7px rgba(112,130,151,.16),inset -3px -3px 7px rgba(255,255,255,.82);
}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:radial-gradient(ellipse at 15% 0%,#eef3f8 0%,transparent 38%),var(--canvas);color:var(--ink)}
.block-container{max-width:1560px;padding:1.55rem 2.1rem 3rem}
h1,h2,h3{font-family:'Manrope',sans-serif!important;letter-spacing:-.035em;color:var(--ink)!important}
h1{font-size:2.05rem!important;font-weight:800!important;line-height:1.12!important}
h2{font-size:1.2rem!important;font-weight:750!important;margin-top:1.1rem!important}
h3{font-size:1rem!important;font-weight:700!important}
p,label,[data-testid="stCaptionContainer"]{color:var(--muted)}
header[data-testid="stHeader"]{background:transparent!important}
[data-testid="stDecoration"]{display:none}
[data-testid="stSidebar"]{background:var(--surface)!important;border-right:1px solid rgba(255,255,255,.75)!important;box-shadow:7px 0 22px rgba(74,91,112,.10)}
[data-testid="stSidebar"]>div{background:var(--surface)!important}
[data-testid="stSidebar"] *{color:var(--ink)}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{color:var(--muted)}
[data-testid="stMetric"]{
 background:var(--surface);border:1px solid var(--line);border-radius:18px;
 padding:17px 18px;box-shadow:var(--raised);min-height:112px
}
[data-testid="stMetricLabel"]{color:var(--muted)!important;font-size:.7rem!important;font-weight:700;letter-spacing:.09em}
[data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;color:var(--ink);font-size:1.8rem!important;font-weight:800}
[data-testid="stMetricDelta"]{font-size:.76rem!important}
div[data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stExpander"]{
 background:var(--surface);border:1px solid var(--line);border-radius:18px;box-shadow:var(--raised);padding:3px
}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,[data-baseweb="textarea"]>div{
 background:var(--surface)!important;border:1px solid rgba(255,255,255,.8)!important;
 border-radius:13px!important;min-height:42px;box-shadow:var(--inset)!important
}
[data-baseweb="select"]>div:focus-within,[data-baseweb="input"]>div:focus-within{
 border-color:var(--accent)!important;box-shadow:0 0 0 3px rgba(49,95,232,.12),var(--inset)!important
}
[data-baseweb="select"] input,[data-baseweb="input"] input{color:var(--ink)!important}
[data-baseweb="popover"] [role="listbox"]{background:var(--surface-hi)!important;border:1px solid var(--line)!important;border-radius:14px!important;box-shadow:0 18px 42px rgba(42,58,79,.2)!important}
[data-baseweb="popover"] [role="option"]{color:var(--ink)!important}
[data-baseweb="popover"] [role="option"]:hover{background:var(--accent-soft)!important}
.stButton>button{
 min-height:40px;border-radius:13px;border:1px solid rgba(255,255,255,.8);
 background:var(--surface);color:var(--ink);font-weight:650;box-shadow:var(--raised-sm);transition:all .16s ease
}
.stButton>button:hover{border-color:rgba(49,95,232,.35);color:var(--accent);background:var(--surface-hi);transform:translateY(-1px)}
.stRadio [role="radiogroup"]{gap:.35rem}
.stRadio [role="radio"]{border:1px solid transparent;border-radius:12px;padding:.5rem .8rem;background:transparent}
.stRadio [role="radio"][aria-checked="true"]{background:var(--surface);border-color:rgba(255,255,255,.8);box-shadow:var(--raised-sm)}
.stRadio [role="radio"] p{font-weight:650;color:var(--ink)}
.eyebrow{color:var(--accent);text-transform:uppercase;letter-spacing:.15em;font-size:.66rem;font-weight:800;margin-bottom:.4rem}
.deck{color:var(--muted);font-size:.94rem;max-width:900px;line-height:1.55;margin:.2rem 0 1.15rem}
.section-note{color:var(--muted);font-size:.82rem;margin-top:-.45rem;margin-bottom:.7rem}
.insight{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:14px;padding:14px 17px;color:var(--ink);margin:.55rem 0 1.1rem;box-shadow:var(--raised-sm)}
.insight b{color:var(--accent)}
hr{border-color:rgba(255,255,255,.72)}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:var(--raised-sm)}
[data-testid="stPlotlyChart"]{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:8px 9px 3px;box-shadow:var(--raised);overflow:visible;min-width:0}
[data-testid="stAlert"]{border-radius:14px}
.top-brand{display:flex;align-items:center;gap:11px;margin-bottom:1.1rem;padding:10px 9px}
.brand-mark{width:38px;height:38px;border-radius:13px;background:linear-gradient(145deg,#416ff0,#2549c5);color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px;font-weight:800;box-shadow:4px 4px 9px rgba(49,95,232,.25),-3px -3px 8px rgba(255,255,255,.7)}
.brand-name{font-family:'Manrope',sans-serif;font-size:1.02rem;font-weight:800;letter-spacing:-.03em;color:var(--ink)}
.brand-sub{font-size:.66rem;color:var(--muted);letter-spacing:.09em;text-transform:uppercase}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"]{display:flex;flex-direction:column;gap:7px}
[data-testid="stSidebar"] [data-testid="stRadio"] label{width:100%;padding:10px 12px;border:1px solid transparent;border-radius:13px;transition:all .16s ease}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:var(--surface);border-color:rgba(255,255,255,.8);box-shadow:var(--raised-sm)}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:var(--surface-hi)}
.workspace-strip{display:flex;align-items:center;gap:10px;margin:0 0 1.2rem;padding:10px 15px;border:1px solid var(--line);border-radius:15px;background:var(--surface);box-shadow:var(--raised-sm);font-size:.7rem;letter-spacing:.1em;font-weight:700}
.workspace-label{color:var(--muted)}.workspace-separator{color:var(--muted);opacity:.55}.workspace-current{color:var(--accent)}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
""", unsafe_allow_html=True)

# The dashboard is intentionally light-only; ignore the host application's theme preference.
PLOT = dict(template="plotly_white",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans", color="#65758a", size=12),
            margin=dict(l=16,r=16,t=42,b=16),
            hoverlabel=dict(bgcolor="#ffffff", font_color="#172538"),
            xaxis=dict(gridcolor="#edf1f5", zerolinecolor="#dfe5e9", linecolor="#dfe5e9"),
            yaxis=dict(gridcolor="#edf1f5", zerolinecolor="#dfe5e9", linecolor="#dfe5e9"))
ACCENT, TEAL, INK, MUTED = "#315fe8", "#20a7a0", "#172538", "#65758a"

from streamlit_app.services.data_access import query
from streamlit_app.components.charts import chart
from streamlit_app.components.metrics import metric_row

def season_filter_sql(season, alias="m"):
    return ("", []) if season == "All seasons" else (f" AND {alias}.season = ?", [season])

def fmt_int(value):
    return f"{int(value):,}" if pd.notna(value) else "—"

def fmt_num(value, digits=1):
    return f"{value:,.{digits}f}" if pd.notna(value) else "—"

if not DATABASE_PATH.exists():
    st.markdown("<div class='eyebrow'>IPL INTELLIGENCE · BALL-BY-BALL</div>", unsafe_allow_html=True)
    st.title("The data is ready. The analysis is loading.")
    with st.spinner("Downloading and validating the prebuilt IPL database..."):
        try:
            install_prebuilt_database()
            st.cache_data.clear()
            st.rerun()
        except Exception as exc:
            st.error(f"Could not install the prebuilt database: {exc}")
            st.stop()

if not PROCESSED_DATABASE_PATH.exists():
    st.markdown("<div class='eyebrow'>IPL INTELLIGENCE · CURATED DATA</div>", unsafe_allow_html=True)
    with st.spinner("Building the processed analytics database from raw data..."):
        try:
            build_processed_database()
            st.cache_data.clear()
        except Exception as exc:
            st.error(f"Could not build the processed database: {exc}")
            st.stop()

# Persistent primary navigation and global controls.
with st.sidebar:
    st.markdown("""
    <div class="top-brand">
      <div class="brand-mark">🏏</div>
      <div><div class="brand-name">IPL Intelligence</div><div class="brand-sub">Analytics workspace</div></div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("<div class='eyebrow'>WORKSPACES</div>", unsafe_allow_html=True)
    page = st.radio("PRIMARY NAVIGATION", ["Overview", "Team Analysis", "Player Analysis"],
                    label_visibility="collapsed")
    st.divider()
    st.markdown("<div class='eyebrow'>GLOBAL FILTERS</div>", unsafe_allow_html=True)
    seasons = query("SELECT DISTINCT season FROM matches WHERE season IS NOT NULL ORDER BY TRY_CAST(season AS INTEGER) DESC").season.astype(str).tolist()
    season = st.selectbox("SEASON", ["All seasons"] + seasons)
    st.divider()
    meta = query("SELECT COUNT(*) matches, COUNT(DISTINCT season) seasons, COUNT(DISTINCT venue) venues FROM matches").iloc[0]
    st.markdown("<div class='eyebrow'>DATA COVERAGE</div>", unsafe_allow_html=True)
    st.caption(f"{fmt_int(meta.matches)} matches")
    st.caption(f"{fmt_int(meta.seasons)} seasons · {fmt_int(meta.venues)} venues")
    if st.button("↻ Refresh source data", use_container_width=True):
        with st.spinner("Checking Cricsheet for changes..."):
            try:
                result = refresh_database(force_download=True)
                processed_result = build_processed_database()
                st.cache_data.clear()
                st.success(f"Raw refresh complete · {result['inserted_or_updated']} source matches changed; {processed_result['matches_changed']} matches processed.")
                st.rerun()
            except Exception as exc:
                st.error(f"Refresh failed: {exc}")

st.markdown("""
<div class="workspace-strip">
 <span class="workspace-label">IPL INTELLIGENCE</span>
 <span class="workspace-separator">/</span>
 <span class="workspace-current">""" + page + """</span>
</div>
""", unsafe_allow_html=True)

season_clause, season_args = season_filter_sql(season)

# Reusable, scoring-aware delivery flags. A wide is not a batter ball; wides and no-balls are not legal bowling balls.
EXTRA_FLAGS = """
WITH extra_flags AS (
 SELECT match_id, innings_number, delivery_number,
        BOOL_OR(extra_type='wides') AS is_wide,
        BOOL_OR(extra_type='noballs') AS is_noball,
        SUM(CASE WHEN extra_type IN ('byes','legbyes','penalty') THEN runs ELSE 0 END) AS non_bowler_runs
 FROM delivery_extras GROUP BY 1,2,3
)
"""


