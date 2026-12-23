"""Team analysis workspace."""
from streamlit_app.common import *
from streamlit_app.components.layout import page_header

def render():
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
