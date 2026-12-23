"""Player analysis workspace."""
from streamlit_app.common import *
from streamlit_app.components.layout import page_header

def render():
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
