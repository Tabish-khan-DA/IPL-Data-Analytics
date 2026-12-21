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
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root {
 --canvas:#101a18; --glass:rgba(255,255,255,.075); --glass-line:rgba(255,255,255,.19);
 --glass-highlight:rgba(255,255,255,.27); --ink:#f3f7f5; --muted:rgba(232,242,237,.68);
 --accent:#a3e6bd;
}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{color:var(--ink);background:radial-gradient(ellipse at 14% 5%,rgba(78,132,108,.27),transparent 34%),radial-gradient(ellipse at 88% 18%,rgba(80,119,105,.18),transparent 30%),linear-gradient(145deg,#101a18 0%,#172722 48%,#101a18 100%);background-attachment:fixed}
.block-container{padding-top:2.1rem;padding-bottom:3rem;max-width:1460px}
h1,h2,h3{font-family:'Space Grotesk',sans-serif!important;letter-spacing:-.035em;color:var(--ink)!important}
h1{font-size:2.35rem!important;font-weight:700!important} h2{font-size:1.35rem!important;margin-top:1.25rem!important} h3{font-size:1.02rem!important}
p,label,[data-testid="stCaptionContainer"]{color:var(--muted)}
[data-testid="stSidebar"]{background:rgba(17,29,25,.48);border-right:1px solid rgba(255,255,255,.12);backdrop-filter:blur(24px) saturate(155%);-webkit-backdrop-filter:blur(24px) saturate(155%)}
[data-testid="stSidebar"]>div{background:transparent}
[data-testid="stSidebar"] *{color:var(--ink)}
[data-testid="stSidebar"] [data-baseweb="select"] *{color:#18241f!important}
[data-testid="stMetric"],div[data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stExpander"]{background:linear-gradient(135deg,rgba(255,255,255,.115),rgba(255,255,255,.045));border:1px solid var(--glass-line);border-top-color:var(--glass-highlight);border-radius:18px;box-shadow:0 12px 34px rgba(0,0,0,.12),inset 0 1px 0 rgba(255,255,255,.08);backdrop-filter:blur(18px) saturate(145%);-webkit-backdrop-filter:blur(18px) saturate(145%)}
[data-testid="stMetric"]{padding:16px 18px}
[data-testid="stMetricLabel"]{color:var(--muted)!important;font-size:.76rem!important;letter-spacing:.07em}
[data-testid="stMetricValue"]{font-family:'Space Grotesk',sans-serif;color:var(--ink);font-size:1.8rem!important}
[data-testid="stMetricDelta"]{color:var(--accent)!important}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,[data-baseweb="textarea"]>div{background:rgba(255,255,255,.09)!important;border:1px solid rgba(255,255,255,.2)!important;border-radius:12px!important;backdrop-filter:blur(14px)}
[data-baseweb="select"] input,[data-baseweb="input"] input{color:var(--ink)!important}
.stButton>button{border:1px solid rgba(255,255,255,.2);border-radius:12px;background:rgba(255,255,255,.09);color:var(--ink);backdrop-filter:blur(14px);transition:background .18s ease,border-color .18s ease,transform .18s ease}
.stButton>button:hover{background:rgba(163,230,189,.15);border-color:rgba(163,230,189,.5);color:var(--ink);transform:translateY(-1px)}
.eyebrow{color:var(--accent);text-transform:uppercase;letter-spacing:.15em;font-size:.7rem;font-weight:700;margin-bottom:.4rem}
.deck{color:var(--muted);font-size:1rem;max-width:850px;margin-bottom:1.2rem}
.section-note{color:var(--muted);font-size:.84rem;margin-top:-.55rem;margin-bottom:.7rem}
.insight{background:rgba(255,255,255,.075);border:1px solid rgba(255,255,255,.16);border-left:3px solid var(--accent);border-radius:14px;padding:14px 17px;color:var(--ink);margin:.4rem 0 1rem 0;backdrop-filter:blur(16px) saturate(145%);-webkit-backdrop-filter:blur(16px) saturate(145%)}
.insight b{color:var(--accent)} .small-label{color:var(--muted);font-size:.76rem;text-transform:uppercase;letter-spacing:.08em}
hr{border-color:rgba(255,255,255,.13)}
[data-testid="stDataFrame"]{border:1px solid var(--glass-line);border-radius:14px;overflow:hidden}
[data-testid="stPlotlyChart"]{background:transparent}
@media(prefers-reduced-transparency:reduce){[data-testid="stMetric"],div[data-testid="stVerticalBlockBorderWrapper"],div[data-testid="stExpander"],[data-testid="stSidebar"]{backdrop-filter:none;-webkit-backdrop-filter:none;background:rgba(24,39,33,.96)}}

/* Keep Streamlit's top chrome visually integrated with the page. */
header[data-testid="stHeader"] { background:transparent !important; }
header[data-testid="stHeader"] [data-testid="stToolbar"] { background:transparent !important; }
[data-testid="stDecoration"] { display:none; }
html[data-theme="light"] {
 --ink:#20332b; --muted:rgba(32,51,43,.68);
 --glass:rgba(255,255,255,.58); --glass-line:rgba(49,93,75,.18);
 --glass-highlight:rgba(255,255,255,.9); --accent:#315D4B;
}
html[data-theme="light"] .stApp {
 color:var(--ink);
 background:radial-gradient(ellipse at 14% 5%,rgba(163,230,189,.28),transparent 34%),
 radial-gradient(ellipse at 88% 18%,rgba(49,93,75,.10),transparent 30%),
 linear-gradient(145deg,#edf4ef 0%,#e4eee8 48%,#f5f8f5 100%);
}
html[data-theme="light"] h1,html[data-theme="light"] h2,html[data-theme="light"] h3,
html[data-theme="light"] p,html[data-theme="light"] label,
html[data-theme="light"] [data-testid="stCaptionContainer"] { color:var(--ink)!important; }
html[data-theme="light"] [data-testid="stSidebar"] {
 background:rgba(255,255,255,.48);border-right:1px solid rgba(49,93,75,.13);
}
html[data-theme="light"] [data-testid="stSidebar"] * { color:#20332b!important; }
html[data-theme="light"] [data-testid="stSidebar"] [data-baseweb="select"] * { color:#20332b!important; }
html[data-theme="light"] [data-testid="stMetric"],
html[data-theme="light"] div[data-testid="stVerticalBlockBorderWrapper"],
html[data-theme="light"] div[data-testid="stExpander"] {
 background:linear-gradient(135deg,rgba(255,255,255,.78),rgba(255,255,255,.43));
 border-color:rgba(49,93,75,.16);border-top-color:rgba(255,255,255,.95);
 box-shadow:0 10px 28px rgba(34,66,49,.07),inset 0 1px 0 rgba(255,255,255,.85);
}
html[data-theme="light"] [data-testid="stMetricLabel"],
html[data-theme="light"] [data-testid="stMetricValue"] { color:#20332b!important; }
html[data-theme="light"] [data-baseweb="select"]>div,
html[data-theme="light"] [data-baseweb="input"]>div,
html[data-theme="light"] [data-baseweb="textarea"]>div {
 background:rgba(255,255,255,.72)!important;border-color:rgba(49,93,75,.2)!important;
}
html[data-theme="light"] [data-baseweb="select"] input,
html[data-theme="light"] [data-baseweb="input"] input { color:#20332b!important; }
html[data-theme="light"] .stButton>button {
 background:rgba(255,255,255,.64);color:#20332b;border-color:rgba(49,93,75,.2);
}
html[data-theme="light"] .stButton>button:hover { background:rgba(163,230,189,.35);color:#20332b; }
html[data-theme="light"] .insight {
 background:rgba(255,255,255,.62);color:#20332b;border-color:rgba(49,93,75,.16);
 border-left-color:#315D4B;
}
html[data-theme="light"] .insight b,html[data-theme="light"] .eyebrow { color:#315D4B; }
html[data-theme="light"] hr { border-color:rgba(49,93,75,.16); }
html[data-theme="light"] [data-testid="stDataFrame"] { border-color:rgba(49,93,75,.18); }
html[data-theme="light"] [data-testid="stAlert"] { color:#20332b; }
</style>
""", unsafe_allow_html=True)

_theme_base = (st.get_option("theme.base") or "dark").lower()
_is_light = _theme_base == "light"
PLOT = dict(template="plotly_white" if _is_light else "plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans", color="#20332b" if _is_light else "rgba(243,247,245,.78)", size=12),
            margin=dict(l=12,r=12,t=38,b=12),
            hoverlabel=dict(bgcolor="#ffffff" if _is_light else "#172722",
                            font_color="#20332b" if _is_light else "#f3f7f5"),
            xaxis=dict(gridcolor="rgba(49,93,75,.12)" if _is_light else "rgba(255,255,255,.09)",
                       zerolinecolor="rgba(49,93,75,.16)" if _is_light else "rgba(255,255,255,.12)"),
            yaxis=dict(gridcolor="rgba(49,93,75,.12)" if _is_light else "rgba(255,255,255,.09)",
                       zerolinecolor="rgba(49,93,75,.16)" if _is_light else "rgba(255,255,255,.12)"))
ACCENT, TEAL, INK, MUTED = ("#315D4B", "#6FAF91", "#20332b", "rgba(32,51,43,.68)") if _is_light else ("#A3E6BD", "#6FAF91", "#F3F7F5", "rgba(232,242,237,.68)")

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

# Global controls and only three primary destinations.
with st.sidebar:
    st.markdown("## 🏏 IPL INTELLIGENCE")
    st.caption("A ball-by-ball view of the tournament")
    page = st.radio("EXPLORE", ["Overview", "Team Analysis", "Player Analysis"], label_visibility="collapsed")
    st.divider()
    seasons = query("SELECT DISTINCT season FROM matches WHERE season IS NOT NULL ORDER BY TRY_CAST(season AS INTEGER) DESC").season.astype(str).tolist()
    season = st.selectbox("SEASON", ["All seasons"] + seasons)
    st.divider()
    st.markdown("**DATASET**")
    meta = query("SELECT COUNT(*) matches, COUNT(DISTINCT season) seasons, COUNT(DISTINCT venue) venues FROM matches").iloc[0]
    st.caption(f"{fmt_int(meta.matches)} matches · {fmt_int(meta.seasons)} seasons")
    if st.button("↻ Refresh source data", use_container_width=True):
        with st.spinner("Checking Cricsheet for changes..."):
            try:
                result = refresh_database(force_download=True)
                st.cache_data.clear()
                st.success(f"Refresh complete · {result['inserted_or_updated']} changed, {result['unchanged']} unchanged.")
                st.rerun()
            except Exception as exc:
                st.error(f"Refresh failed: {exc}")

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
