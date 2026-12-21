import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import DATABASE_PATH
from src.database.connection import get_connection
from src.ingestion.prebuilt_database import install_prebuilt_database
from src.ingestion.refresh_database import refresh_database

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
[data-testid="stPlotlyChart"]{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:8px 9px 3px;box-shadow:var(--raised)}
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
html[data-theme="dark"]{
 --canvas:#1a2633;--surface:#233343;--surface-hi:#2b3e50;--ink:#edf3f8;--muted:#a6b7c8;
 --line:rgba(255,255,255,.08);--accent:#8eabff;--accent-soft:#30486d;--teal:#55c8bd;
 --raised:8px 8px 18px rgba(8,16,25,.42),-7px -7px 18px rgba(62,83,105,.22);
 --raised-sm:4px 4px 10px rgba(8,16,25,.34),-4px -4px 10px rgba(62,83,105,.18);
 --inset:inset 3px 3px 7px rgba(8,16,25,.3),inset -3px -3px 7px rgba(62,83,105,.18)
}
html[data-theme="dark"] .stApp{background:radial-gradient(ellipse at 15% 0%,#2a3b4d 0%,transparent 40%),var(--canvas)}
html[data-theme="dark"] [data-testid="stSidebar"]{background:var(--surface)!important;border-color:var(--line)!important;box-shadow:7px 0 22px rgba(0,0,0,.2)}
html[data-theme="dark"] [data-testid="stSidebar"] *{color:var(--ink)}
html[data-theme="dark"] [data-baseweb="select"]>div,html[data-theme="dark"] [data-baseweb="input"]>div,html[data-theme="dark"] [data-baseweb="textarea"]>div{background:var(--surface-hi)!important;border-color:var(--line)!important}
html[data-theme="dark"] [data-baseweb="select"] input,html[data-theme="dark"] [data-baseweb="input"] input{color:var(--ink)!important}
html[data-theme="dark"] [data-baseweb="popover"] [role="listbox"]{background:var(--surface-hi)!important;border-color:var(--line)!important}
html[data-theme="dark"] [data-baseweb="popover"] [role="option"]{color:var(--ink)!important}
html[data-theme="dark"] [data-baseweb="popover"] [role="option"]:hover{background:var(--accent-soft)!important}
html[data-theme="dark"] .stRadio [role="radio"][aria-checked="true"]{background:var(--surface-hi);border-color:var(--line)}
html[data-theme="dark"] .stRadio [role="radio"] p{color:var(--ink)}
html[data-theme="dark"] .insight{background:var(--surface);color:var(--ink)}
</style>
""", unsafe_allow_html=True)

_theme_base = (st.get_option("theme.base") or "light").lower()
_is_light = _theme_base == "light"
PLOT = dict(template="plotly_white" if _is_light else "plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans", color="#65727e" if _is_light else "#a3b0b8", size=12),
            margin=dict(l=16,r=16,t=42,b=16),
            hoverlabel=dict(bgcolor="#ffffff" if _is_light else "#202e37",
                            font_color="#17232d" if _is_light else "#edf2f4"),
            xaxis=dict(gridcolor="#edf0f2" if _is_light else "#30404a",
                       zerolinecolor="#dfe5e9" if _is_light else "#40515b",
                       linecolor="#dfe5e9" if _is_light else "#40515b"),
            yaxis=dict(gridcolor="#edf0f2" if _is_light else "#30404a",
                       zerolinecolor="#dfe5e9" if _is_light else "#40515b",
                       linecolor="#dfe5e9" if _is_light else "#40515b"))
ACCENT, TEAL, INK, MUTED = ("#26745c", "#79a994", "#17232d", "#65727e") if _is_light else ("#83c9a8", "#6da88d", "#edf2f4", "#a3b0b8")

@st.cache_data(ttl=300, show_spinner=False)
def query(sql, params=None):
    con = get_connection(read_only=True)
    try:
        return con.execute(sql, params or []).df()
    finally:
        con.close()

def chart(fig, height=340):
    fig.update_layout(**PLOT, height=height)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def metric_row(items):
    cols = st.columns(len(items))
    for col, (label, value, help_text) in zip(cols, items):
        col.metric(label, value, help=help_text)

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
                st.cache_data.clear()
                st.success(f"Refresh complete · {result['inserted_or_updated']} changed, {result['unchanged']} unchanged.")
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

def page_header(kicker, title, deck):
    st.markdown(f"<div class='eyebrow'>{kicker}</div>", unsafe_allow_html=True)
    st.title(title)
    st.markdown(f"<div class='deck'>{deck}</div>", unsafe_allow_html=True)
    st.markdown("<hr style='margin:.8rem 0 1.2rem;border:0;border-top:1px solid var(--line)'>", unsafe_allow_html=True)

if page == "Overview":
    page_header("TOURNAMENT VIEW", "IPL, in perspective.", "A tournament-wide read of scoring, results and the teams shaping each season.")
    summary = query(f"""
      SELECT COUNT(*) matches, COUNT(DISTINCT season) seasons, COUNT(DISTINCT venue) venues,
             COUNT(DISTINCT winner) winning_teams
      FROM matches m WHERE 1=1 {season_clause}
    """, season_args).iloc[0]
    runs = query(f"SELECT COALESCE(SUM(d.total_runs),0) runs FROM deliveries d JOIN matches m USING(match_id) WHERE 1=1 {season_clause}", season_args).iloc[0,0]
    wickets = query(f"SELECT COUNT(*) wickets FROM wickets w JOIN matches m USING(match_id) WHERE 1=1 {season_clause}", season_args).iloc[0,0]
    metric_row([("MATCHES",fmt_int(summary.matches),"Matches in the selected scope"),
                ("TOTAL RUNS",fmt_int(runs),"All recorded delivery runs"),
                ("WICKETS",fmt_int(wickets),"Recorded dismissals"),
                ("VENUES",fmt_int(summary.venues),"Distinct grounds represented")])
    st.markdown("")
    left, right = st.columns([1.55,1])
    with left:
        st.subheader("How the scoring environment has changed")
        trend = query(f"""
          SELECT m.season, COUNT(DISTINCT m.match_id) matches,
                 SUM(d.total_runs) runs,
                 ROUND(SUM(d.total_runs)*1.0/NULLIF(COUNT(DISTINCT m.match_id),0),1) runs_per_match
          FROM matches m JOIN deliveries d USING(match_id)
          WHERE m.season IS NOT NULL {season_clause}
          GROUP BY m.season ORDER BY TRY_CAST(m.season AS INTEGER)
        """, season_args)
        if not trend.empty:
            fig=px.line(trend,x="season",y="runs_per_match",markers=True,
                        labels={"season":"Season","runs_per_match":"Runs per match"})
            fig.update_traces(line=dict(color=ACCENT,width=3),marker=dict(size=8))
            chart(fig,330)
        else: st.info("No season trend is available for this selection.")
    with right:
        st.subheader("Where the runs come from")
        split = query(f"""
          SELECT CASE WHEN d.is_six THEN 'Sixes' WHEN d.is_four THEN 'Fours' ELSE 'Other runs' END run_type,
                 SUM(CASE WHEN d.is_four OR d.is_six THEN d.batter_runs ELSE d.total_runs END) runs
          FROM deliveries d JOIN matches m USING(match_id) WHERE 1=1 {season_clause}
          GROUP BY 1 ORDER BY runs DESC
        """, season_args)
        if not split.empty:
            fig=px.pie(split,names="run_type",values="runs",hole=.68,color="run_type",
                       color_discrete_map={"Sixes":ACCENT,"Fours":TEAL,"Other runs":"#cbd2d0"})
            fig.update_traces(textinfo="percent",sort=False)
            chart(fig,330)
    st.subheader("The franchises setting the pace")
    standings = query(f"""
      WITH team_aliases AS (
       SELECT DISTINCT mp.match_id,
         CASE
           WHEN LOWER(TRIM(mp.team)) IN ('royal challengers bangalore','royal challengers bengaluru') THEN 'Royal Challengers Bengaluru'
           WHEN LOWER(TRIM(mp.team)) IN ('rising pune supergiant','rising pune supergiants') THEN 'Rising Pune Supergiant'
           WHEN LOWER(TRIM(mp.team)) IN ('delhi daredevils','delhi capitals') THEN 'Delhi Capitals'
           WHEN LOWER(TRIM(mp.team)) IN ('kings xi punjab','punjab kings') THEN 'Punjab Kings'
           ELSE TRIM(mp.team)
         END AS franchise
       FROM match_players mp
      ),
      winner_aliases AS (
       SELECT m.match_id,
         CASE
           WHEN LOWER(TRIM(m.winner)) IN ('royal challengers bangalore','royal challengers bengaluru') THEN 'Royal Challengers Bengaluru'
           WHEN LOWER(TRIM(m.winner)) IN ('rising pune supergiant','rising pune supergiants') THEN 'Rising Pune Supergiant'
           WHEN LOWER(TRIM(m.winner)) IN ('delhi daredevils','delhi capitals') THEN 'Delhi Capitals'
           WHEN LOWER(TRIM(m.winner)) IN ('kings xi punjab','punjab kings') THEN 'Punjab Kings'
           ELSE TRIM(m.winner)
         END AS winning_franchise
       FROM matches m
      ),
      results AS (
       SELECT t.franchise, COUNT(*) matches,
              COUNT(*) FILTER(WHERE w.winning_franchise=t.franchise) wins,
              COUNT(*) FILTER(WHERE w.winning_franchise IS NOT NULL AND w.winning_franchise<>t.franchise) losses,
              COUNT(*) FILTER(WHERE w.winning_franchise IS NULL) no_result
       FROM team_aliases t
       JOIN matches m USING(match_id)
       LEFT JOIN winner_aliases w USING(match_id)
       WHERE 1=1 {season_clause}
       GROUP BY t.franchise
      )
      SELECT franchise, matches, wins, losses, no_result,
             ROUND(100.0*wins/NULLIF(matches,0),1) win_pct
      FROM results ORDER BY win_pct DESC, wins DESC
    """, season_args)
    if not standings.empty:
        fig=px.bar(standings.sort_values(["win_pct","wins"]),x="win_pct",y="franchise",orientation="h",
                   color="win_pct",color_continuous_scale=["#dce7e3",TEAL],
                   labels={"win_pct":"Win rate (%)","franchise":""},
                   hover_data=["matches","wins","losses","no_result"])
        fig.update_coloraxes(showscale=False)
        chart(fig, max(320, len(standings)*27))
        st.caption("Historical team-name variants are consolidated for Royal Challengers Bengaluru, Delhi Capitals, Punjab Kings and Rising Pune Supergiant. Win rate = wins ÷ matches played; no-results remain in the denominator and are shown in the hover details.")
    col1,col2=st.columns(2)
    with col1:
        st.subheader("Batting leaders")
        leaders=query(f"""
          SELECT d.batter player, SUM(d.batter_runs) runs, COUNT(*) FILTER(WHERE COALESCE(x.is_wide,FALSE)=FALSE) balls,
                 ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE COALESCE(x.is_wide,FALSE)=FALSE),0),1) strike_rate
          FROM deliveries d JOIN matches m USING(match_id)
          LEFT JOIN (SELECT match_id,innings_number,delivery_number,BOOL_OR(extra_type='wides') is_wide FROM delivery_extras GROUP BY 1,2,3) x USING(match_id,innings_number,delivery_number)
          WHERE 1=1 {season_clause} GROUP BY d.batter ORDER BY runs DESC LIMIT 8
        """,season_args)
        if not leaders.empty:
            fig=px.bar(leaders.sort_values("runs"),x="runs",y="player",orientation="h",
                       labels={"runs":"Runs","player":""},color_discrete_sequence=[ACCENT],hover_data=["strike_rate"])
            chart(fig,300)
    with col2:
        st.subheader("Most frequent dismissals")
        dismissals=query(f"SELECT w.dismissal_kind dismissal, COUNT(*) wickets FROM wickets w JOIN matches m USING(match_id) WHERE 1=1 {season_clause} GROUP BY 1 ORDER BY wickets DESC LIMIT 8",season_args)
        if not dismissals.empty:
            fig=px.bar(dismissals.sort_values("wickets"),x="wickets",y="dismissal",orientation="h",
                       labels={"wickets":"Dismissals","dismissal":""},color_discrete_sequence=[TEAL])
            chart(fig,300)
    st.markdown("<div class='insight'><b>How to read this page:</b> start with the scoring trend, then compare franchise win rates and the batting leaders. Use Team Analysis to investigate the reasons behind a team's results, and Player Analysis to inspect individual match-ups.</div>",unsafe_allow_html=True)

elif page == "Team Analysis":
    page_header("FRANCHISE DEEP DIVE", "One team. Every angle.", "Track a franchise across seasons, understand how it scores and takes wickets, and inspect the opponents and conditions behind its results.")
    teams=query("SELECT DISTINCT team FROM match_players WHERE team IS NOT NULL ORDER BY team").team.astype(str).tolist()
    if not teams:
        st.warning("No team records are available in match_players.")
        st.stop()
    team=st.selectbox("SELECT FRANCHISE",teams)
    team_args=[team]+season_args
    profile=query(f"""
      WITH team_matches AS (
       SELECT DISTINCT mp.match_id, mp.team FROM match_players mp WHERE mp.team=?
      ), scores AS (
       SELECT i.match_id, SUM(d.total_runs) runs FROM innings i JOIN deliveries d USING(match_id,innings_number)
       WHERE i.batting_team=? GROUP BY i.match_id
      )
      SELECT COUNT(*) matches, COUNT(*) FILTER(WHERE m.winner=?) wins,
             COUNT(*) FILTER(WHERE m.winner IS NOT NULL AND m.winner<>?) losses,
             ROUND(AVG(s.runs),1) avg_runs
      FROM team_matches tm JOIN matches m USING(match_id)
      LEFT JOIN scores s USING(match_id) WHERE 1=1 {season_clause}
    """,[team,team,team,team]+season_args).iloc[0]
    metric_row([("MATCHES",fmt_int(profile.matches),"Matches represented in the source"),
                ("WINS",fmt_int(profile.wins),"Matches won"),
                ("LOSSES",fmt_int(profile.losses),"Decided matches lost"),
                ("AVG TEAM SCORE",fmt_num(profile.avg_runs),"Average runs in matches where this team batted")])
    st.markdown("")
    left,right=st.columns([1.4,1])
    with left:
        st.subheader("Season-by-season performance")
        trend=query(f"""
          WITH tm AS (SELECT DISTINCT match_id,team FROM match_players WHERE team=?)
          SELECT m.season, COUNT(*) matches, COUNT(*) FILTER(WHERE m.winner=?) wins,
                 ROUND(100.0*COUNT(*) FILTER(WHERE m.winner=?)/NULLIF(COUNT(*),0),1) win_pct
          FROM tm JOIN matches m USING(match_id) WHERE 1=1 {season_clause}
          GROUP BY m.season ORDER BY TRY_CAST(m.season AS INTEGER)
        """,[team,team,team]+season_args)
        if not trend.empty:
            fig=go.Figure()
            fig.add_trace(go.Bar(x=trend.season,y=trend.matches,name="Matches",marker_color="#dce3e0",yaxis="y"))
            fig.add_trace(go.Scatter(x=trend.season,y=trend.win_pct,name="Win rate",mode="lines+markers",
                                     line=dict(color=ACCENT,width=3),marker=dict(size=8),yaxis="y2"))
            fig.update_layout(yaxis=dict(title="Matches"),yaxis2=dict(title="Win rate (%)",overlaying="y",side="right",range=[0,100]),legend=dict(orientation="h",y=1.12))
            chart(fig,340)
    with right:
        st.subheader("How results were decided")
        outcomes=query(f"""
          SELECT CASE WHEN m.winner=? THEN 'Won' WHEN m.winner IS NULL THEN 'No result' ELSE 'Lost' END result,
                 COUNT(*) matches
          FROM (SELECT DISTINCT match_id FROM match_players WHERE team=?) t
          JOIN matches m USING(match_id) WHERE 1=1 {season_clause} GROUP BY 1
        """,[team,team]+season_args)
        if not outcomes.empty:
            fig=px.pie(outcomes,names="result",values="matches",hole=.65,
                       color="result",color_discrete_map={"Won":TEAL,"Lost":ACCENT,"No result":"#cbd2d0"})
            chart(fig,340)
    st.subheader("Scoring profile")
    a,b=st.columns(2)
    with a:
        st.markdown("**Runs by innings phase**")
        phase=query(f"""
          SELECT CASE WHEN d.over_number<6 THEN 'Powerplay' WHEN d.over_number<15 THEN 'Middle overs' ELSE 'Death overs' END phase,
                 SUM(d.total_runs) runs, COUNT(*) deliveries
          FROM deliveries d JOIN innings i USING(match_id,innings_number) JOIN matches m USING(match_id)
          WHERE i.batting_team=? {season_clause} GROUP BY 1
        """,[team]+season_args)
        if not phase.empty:
            order=["Powerplay","Middle overs","Death overs"]; phase["phase"]=pd.Categorical(phase.phase,order,ordered=True); phase=phase.sort_values("phase")
            fig=px.bar(phase,x="phase",y="runs",color="phase",color_discrete_map={"Powerplay":TEAL,"Middle overs":"#9aa9a4","Death overs":ACCENT},labels={"phase":"","runs":"Runs"})
            fig.update_layout(showlegend=False); chart(fig,300)
    with b:
        st.markdown("**Where the team has played**")
        venues=query(f"""
          SELECT m.venue, COUNT(DISTINCT m.match_id) matches,
                 COUNT(DISTINCT m.match_id) FILTER(WHERE m.winner=?) wins
          FROM (SELECT DISTINCT match_id FROM match_players WHERE team=?) t
          JOIN matches m USING(match_id) WHERE 1=1 {season_clause}
          GROUP BY m.venue ORDER BY matches DESC LIMIT 10
        """,[team,team]+season_args)
        if not venues.empty:
            fig=px.bar(venues.sort_values("matches"),x="matches",y="venue",orientation="h",
                       color="wins",color_continuous_scale=["#dce7e3",TEAL],labels={"matches":"Matches","venue":"","wins":"Wins"})
            chart(fig,300)
    st.subheader("Opponent record")
    opponents=query(f"""
      WITH own AS (SELECT DISTINCT match_id FROM match_players WHERE team=?),
      opposition AS (SELECT DISTINCT mp.match_id,mp.team opponent FROM match_players mp JOIN own USING(match_id) WHERE mp.team<>?)
      SELECT o.opponent, COUNT(*) matches, COUNT(*) FILTER(WHERE m.winner=?) wins,
             ROUND(100.0*COUNT(*) FILTER(WHERE m.winner=?)/NULLIF(COUNT(*),0),1) win_pct
      FROM opposition o JOIN matches m USING(match_id) WHERE 1=1 {season_clause}
      GROUP BY o.opponent ORDER BY matches DESC
    """,[team,team,team,team]+season_args)
    if not opponents.empty:
        fig=px.bar(opponents.sort_values("win_pct"),x="win_pct",y="opponent",orientation="h",
                   color="win_pct",color_continuous_scale=["#f3d9d0",ACCENT],
                   labels={"win_pct":"Win rate (%)","opponent":""},hover_data=["matches","wins"])
        fig.update_coloraxes(showscale=False); chart(fig,max(300,len(opponents)*28))
        st.dataframe(opponents.rename(columns={"opponent":"Opponent","matches":"Matches","wins":"Wins","win_pct":"Win rate %"}),use_container_width=True,hide_index=True)
    st.subheader("Players contributing most runs")
    contributors=query(f"""
      SELECT d.batter player, SUM(d.batter_runs) runs, COUNT(*) FILTER(WHERE COALESCE(x.is_wide,FALSE)=FALSE) balls,
             ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE COALESCE(x.is_wide,FALSE)=FALSE),0),1) strike_rate
      FROM deliveries d JOIN innings i USING(match_id,innings_number) JOIN matches m USING(match_id)
      LEFT JOIN (SELECT match_id,innings_number,delivery_number,BOOL_OR(extra_type='wides') is_wide FROM delivery_extras GROUP BY 1,2,3) x USING(match_id,innings_number,delivery_number)
      WHERE i.batting_team=? {season_clause} GROUP BY d.batter ORDER BY runs DESC LIMIT 12
    """,[team]+season_args)
    if not contributors.empty:
        fig=px.bar(contributors.sort_values("runs"),x="runs",y="player",orientation="h",color="strike_rate",
                   color_continuous_scale=["#dce7e3",TEAL],labels={"runs":"Runs","player":"","strike_rate":"Strike rate"})
        chart(fig,380)

elif page == "Player Analysis":
    page_header("PLAYER DEEP DIVE", "The player behind the numbers.", "Explore career output, season progression, scoring patterns and performance against a chosen franchise or another player.")
    players=query("SELECT DISTINCT player FROM match_players WHERE player IS NOT NULL UNION SELECT DISTINCT batter FROM deliveries WHERE batter IS NOT NULL UNION SELECT DISTINCT bowler FROM deliveries WHERE bowler IS NOT NULL ORDER BY 1").iloc[:,0].astype(str).tolist()
    if not players:
        st.warning("No player records are available in the current database.")
        st.stop()
    p1,p2=st.columns([1,1])
    with p1: player=st.selectbox("PLAYER",players)
    with p2:
        franchises=query("SELECT DISTINCT team FROM match_players WHERE team IS NOT NULL ORDER BY team").team.astype(str).tolist()
        franchise=st.selectbox("OPPOSITION FRANCHISE",["All opponents"]+franchises)
    player_args=[player]+season_args
    batting=query(f"""
      {EXTRA_FLAGS}
      SELECT SUM(d.batter_runs) runs,
             COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)) balls_faced,
             COUNT(*) FILTER(WHERE d.is_four) fours, COUNT(*) FILTER(WHERE d.is_six) sixes,
             COUNT(DISTINCT d.match_id) matches,
             ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)),0),2) strike_rate
      FROM deliveries d JOIN matches m USING(match_id)
      LEFT JOIN extra_flags x USING(match_id,innings_number,delivery_number)
      WHERE d.batter=? {season_clause}
    """,player_args).iloc[0]
    bowling=query(f"""
      {EXTRA_FLAGS},
      wicket_flags AS (
        SELECT match_id, innings_number, delivery_number,
               BOOL_OR(dismissal_kind IN ('bowled','caught','caught and bowled','lbw','stumped','hit wicket')) AS credited
        FROM wickets GROUP BY 1,2,3
      )
      SELECT COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE) AND NOT COALESCE(x.is_noball,FALSE)) legal_balls,
             SUM(d.total_runs-COALESCE(x.non_bowler_runs,0)) conceded,
             COUNT(*) FILTER(WHERE COALESCE(w.credited,FALSE)) credited_wickets
      FROM deliveries d JOIN matches m USING(match_id)
      LEFT JOIN extra_flags x USING(match_id,innings_number,delivery_number)
      LEFT JOIN wicket_flags w USING(match_id,innings_number,delivery_number)
      WHERE d.bowler=? {season_clause}
    """,[player]+season_args).iloc[0]
    metric_row([("RUNS",fmt_int(batting.runs),"Batter runs credited to the player"),
                ("STRIKE RATE",fmt_num(batting.strike_rate,2),"Batter runs per ball faced × 100; wides excluded"),
                ("FOURS / SIXES",f"{fmt_int(batting.fours)} / {fmt_int(batting.sixes)}","Recorded boundary deliveries"),
                ("WICKETS",fmt_int(bowling.credited_wickets),"Dismissal types credited to the bowler")])
    st.markdown("")
    left,right=st.columns([1.3,1])
    with left:
        st.subheader("Career output by season")
        trend=query(f"""
          SELECT m.season, SUM(d.batter_runs) runs,
                 COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)) balls,
                 ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)),0),1) strike_rate
          FROM deliveries d JOIN matches m USING(match_id)
          LEFT JOIN (SELECT match_id,innings_number,delivery_number,BOOL_OR(extra_type='wides') is_wide FROM delivery_extras GROUP BY 1,2,3) x USING(match_id,innings_number,delivery_number)
          WHERE d.batter=? {season_clause} GROUP BY m.season ORDER BY TRY_CAST(m.season AS INTEGER)
        """,[player]+season_args)
        if not trend.empty:
            fig=go.Figure()
            fig.add_trace(go.Bar(x=trend.season,y=trend.runs,name="Runs",marker_color="#dce3e0"))
            fig.add_trace(go.Scatter(x=trend.season,y=trend.strike_rate,name="Strike rate",mode="lines+markers",
                                     line=dict(color=ACCENT,width=3),yaxis="y2"))
            fig.update_layout(yaxis=dict(title="Runs"),yaxis2=dict(title="Strike rate",overlaying="y",side="right"),legend=dict(orientation="h",y=1.12))
            chart(fig,340)
    with right:
        st.subheader("Batting style")
        if pd.notna(batting.runs) and (batting.fours or batting.sixes):
            boundary_data=pd.DataFrame({"Scoring type":["Fours","Sixes","Other batter runs"],"Runs":[int(batting.fours)*4,int(batting.sixes)*6,max(0,int(batting.runs)-int(batting.fours)*4-int(batting.sixes)*6)]})
            fig=px.pie(boundary_data,names="Scoring type",values="Runs",hole=.65,
                       color="Scoring type",color_discrete_map={"Fours":TEAL,"Sixes":ACCENT,"Other batter runs":"#cbd2d0"})
            chart(fig,340)
        else: st.info("Not enough batting data to show a scoring split.")
    st.subheader("Player vs franchise")
    if franchise == player:
        st.info("Choose a franchise, not the player's name.")
    else:
        opposition_filter="" if franchise=="All opponents" else " AND EXISTS (SELECT 1 FROM match_players opp WHERE opp.match_id=d.match_id AND opp.team=?) AND EXISTS (SELECT 1 FROM match_players own WHERE own.match_id=d.match_id AND own.player=? AND own.team<>?)"
        params=[player]+season_args
        if franchise!="All opponents": params += [franchise,player,franchise]
        vs=query(f"""
          SELECT SUM(d.batter_runs) runs, COUNT(DISTINCT d.match_id) matches,
                 COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)) balls,
                 ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)),0),2) strike_rate,
                 COUNT(*) FILTER(WHERE d.is_four) fours, COUNT(*) FILTER(WHERE d.is_six) sixes
          FROM deliveries d JOIN matches m USING(match_id)
          LEFT JOIN (SELECT match_id,innings_number,delivery_number,BOOL_OR(extra_type='wides') is_wide FROM delivery_extras GROUP BY 1,2,3) x USING(match_id,innings_number,delivery_number)
          WHERE d.batter=? {season_clause} {opposition_filter}
        """,params).iloc[0]
        label="across all opponents" if franchise=="All opponents" else f"against {franchise}"
        st.markdown(f"<div class='insight'><b>{player}</b> {label}: <b>{fmt_int(vs.runs)} runs</b> from {fmt_int(vs.balls)} balls in {fmt_int(vs.matches)} matches, at a strike rate of <b>{fmt_num(vs.strike_rate,2)}</b>. Boundary count: {fmt_int(vs.fours)} fours and {fmt_int(vs.sixes)} sixes.</div>",unsafe_allow_html=True)
        byseason=query(f"""
          SELECT m.season, SUM(d.batter_runs) runs,
                 COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)) balls,
                 ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)),0),1) strike_rate
          FROM deliveries d JOIN matches m USING(match_id)
          LEFT JOIN (SELECT match_id,innings_number,delivery_number,BOOL_OR(extra_type='wides') is_wide FROM delivery_extras GROUP BY 1,2,3) x USING(match_id,innings_number,delivery_number)
          WHERE d.batter=? {season_clause} {opposition_filter}
          GROUP BY m.season ORDER BY TRY_CAST(m.season AS INTEGER)
        """,params)
        if not byseason.empty:
            fig=px.bar(byseason,x="season",y="runs",color="strike_rate",color_continuous_scale=["#dce7e3",ACCENT],
                       labels={"season":"Season","runs":"Runs","strike_rate":"Strike rate"})
            chart(fig,300)
    st.subheader("Player comparison")
    other=st.selectbox("COMPARE WITH",["Select another player"]+[p for p in players if p!=player])
    if other!="Select another player":
        comparison=query(f"""
          SELECT d.batter player, SUM(d.batter_runs) runs,
                 COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)) balls,
                 ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE NOT COALESCE(x.is_wide,FALSE)),0),1) strike_rate,
                 COUNT(*) FILTER(WHERE d.is_four) fours, COUNT(*) FILTER(WHERE d.is_six) sixes
          FROM deliveries d JOIN matches m USING(match_id)
          LEFT JOIN (SELECT match_id,innings_number,delivery_number,BOOL_OR(extra_type='wides') is_wide FROM delivery_extras GROUP BY 1,2,3) x USING(match_id,innings_number,delivery_number)
          WHERE d.batter IN (?,?) {season_clause} GROUP BY d.batter
        """,[player,other]+season_args)
        if not comparison.empty:
            fig=px.scatter(comparison,x="runs",y="strike_rate",size="balls",color="player",text="player",
                           color_discrete_sequence=[ACCENT,TEAL],labels={"runs":"Career runs","strike_rate":"Strike rate","balls":"Balls faced"})
            fig.update_traces(textposition="top center",marker=dict(opacity=.85,line=dict(width=1,color="#fff")))
            chart(fig,350)
            st.dataframe(comparison.rename(columns={"player":"Player","runs":"Runs","balls":"Balls faced","strike_rate":"Strike rate","fours":"Fours","sixes":"Sixes"}),use_container_width=True,hide_index=True)
    st.caption("Metric note: batting balls faced exclude wides. Bowling legal-ball and credited-wicket summaries are provisional pending full validation of every Cricsheet extras and dismissal edge case. Use the underlying scorecard as the authority for edge-case disputes.")

st.divider()
st.caption("IPL Intelligence · Built on Cricsheet ball-by-ball data · Metrics are scoped to the selected source coverage.")
