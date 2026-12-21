"""Tournament overview workspace."""
from streamlit_app.common import *
from streamlit_app.components.layout import page_header

def render():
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
