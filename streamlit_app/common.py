"""Streamlit bootstrap. All application reads use data/processed/ipl_processed.duckdb only."""
from pathlib import Path
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st
from src.paths import PROCESSED_DATABASE_PATH

st.set_page_config(page_title="IPL Intelligence", page_icon="🏏", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--canvas:#dce5ee;--surface:#e8eef4;--ink:#172538;--muted:#65758a;--line:rgba(255,255,255,.72);--accent:#315fe8;--teal:#20a7a0}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}.stApp{background:var(--canvas);color:var(--ink)}
.block-container{max-width:1500px;padding:1.6rem 2rem 3rem}h1,h2,h3{font-family:'Manrope',sans-serif!important;color:var(--ink)!important;letter-spacing:-.03em}
[data-testid="stSidebar"]{background:var(--surface)!important;border-right:1px solid var(--line)}
[data-testid="stMetric"]{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:6px 6px 14px rgba(112,130,151,.16),-6px -6px 14px rgba(255,255,255,.8)}
[data-testid="stMetricLabel"]{color:var(--muted)!important;font-size:.7rem!important;font-weight:700;letter-spacing:.08em}
[data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;color:var(--ink);font-weight:800}
.stButton>button{border-radius:12px;background:var(--surface);border:1px solid var(--line)}
.eyebrow{color:var(--accent);text-transform:uppercase;letter-spacing:.15em;font-size:.66rem;font-weight:800;margin-bottom:.4rem}
.deck{color:var(--muted);font-size:.94rem;line-height:1.55;margin:.2rem 0 1.15rem}
[data-testid="stDataFrame"],[data-testid="stPlotlyChart"]{border:1px solid var(--line);border-radius:14px;overflow:hidden}
.insight{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:13px;padding:13px 16px;margin:.6rem 0 1rem}
.brand{font-family:'Manrope',sans-serif;font-weight:800;color:var(--ink);font-size:1.05rem}
</style>
""", unsafe_allow_html=True)

ACCENT, TEAL, MUTED = "#315fe8", "#20a7a0", "#65758a"

if not PROCESSED_DATABASE_PATH.exists():
    st.error(f"Processed database not found: {PROCESSED_DATABASE_PATH}. Build it from the notebook pipeline first.")
    st.stop()

@st.cache_data(ttl=300, show_spinner=False)
def query(sql, params=None):
    """Read-only connection to the processed database; no raw DB fallback."""
    con = duckdb.connect(str(PROCESSED_DATABASE_PATH), read_only=True)
    try:
        return con.execute(sql, params or []).df()
    finally:
        con.close()

try:
    MATCH_COLUMNS = query("DESCRIBE SELECT * FROM matches")["column_name"].tolist()
except Exception as exc:
    st.error(f"Expected table 'matches' is missing from the processed database: {exc}")
    st.stop()

required = {"match_id","team_1","team_2","match_date","season","venue","city","toss_winner","toss_decision","match_winner","won_by_runs","won_by_wickets","outcome_method","outcome_result","player_of_match"}
missing = required.difference(MATCH_COLUMNS)
if missing:
    st.error("The processed matches table is missing columns: " + ", ".join(sorted(missing)))
    st.stop()

with st.sidebar:
    st.markdown('<div class="brand">🏏 IPL Intelligence</div><div class="eyebrow">MATCH ANALYTICS</div>', unsafe_allow_html=True)
    st.markdown("<div class='eyebrow'>WORKSPACES</div>", unsafe_allow_html=True)
    page = st.radio("Navigation", ["Overview", "Match Analysis"], label_visibility="collapsed")
    st.divider()
    st.markdown("<div class='eyebrow'>GLOBAL FILTER</div>", unsafe_allow_html=True)
    seasons = query("SELECT DISTINCT CAST(season AS VARCHAR) season FROM matches WHERE season IS NOT NULL ORDER BY TRY_CAST(season AS INTEGER) DESC").season.tolist()
    season = st.selectbox("SEASON", ["All seasons"] + seasons)

season_clause, season_args = ("", []) if season == "All seasons" else (" AND CAST(m.season AS VARCHAR) = ?", [season])

def fmt_int(value):
    return f"{int(value):,}" if pd.notna(value) else "—"

def page_header(kicker, title, deck):
    st.markdown(f"<div class='eyebrow'>{kicker}</div>", unsafe_allow_html=True)
    st.title(title)
    st.markdown(f"<div class='deck'>{deck}</div>", unsafe_allow_html=True)
    st.divider()

def metric_row(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)
