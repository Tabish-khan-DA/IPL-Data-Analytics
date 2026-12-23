"""Tournament overview based only on the processed matches table."""
from streamlit_app.common import *

def render():
    page_header("TOURNAMENT OVERVIEW", "IPL, in perspective.",
                "A match-level view of seasons, franchises, venues, toss decisions and results.")
    where = f"WHERE 1=1 {season_clause}"
    summary = query(f"""
        SELECT COUNT(*) matches, COUNT(DISTINCT season) seasons,
               COUNT(DISTINCT venue) venues,
               COUNT(DISTINCT match_winner) winning_teams,
               COUNT(*) FILTER (WHERE match_winner IS NULL) no_results
        FROM matches m {where}
    """, season_args).iloc[0]
    teams = query(f"""
        SELECT COUNT(DISTINCT team) FROM (
          SELECT team_1 team FROM matches m {where}
          UNION ALL SELECT team_2 team FROM matches m {where}
        ) t
    """, season_args + season_args).iloc[0,0]
    metric_row([
        ("MATCHES",fmt_int(summary.matches),"Matches in selected scope"),
        ("SEASONS",fmt_int(summary.seasons),"Distinct seasons"),
        ("FRANCHISES",fmt_int(teams),"Distinct participating team names"),
        ("VENUES",fmt_int(summary.venues),"Distinct grounds"),
        ("NO RESULTS",fmt_int(summary.no_results),"Matches without a recorded winner"),
    ])
    left,right=st.columns([1.3,1])
    with left:
        st.subheader("Matches played by season")
        trend=query("SELECT CAST(season AS VARCHAR) season, COUNT(*) matches FROM matches WHERE season IS NOT NULL GROUP BY season ORDER BY TRY_CAST(season AS INTEGER)")
        fig=px.bar(trend,x="season",y="matches",labels={"season":"Season","matches":"Matches"},color_discrete_sequence=[ACCENT])
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("Toss decision")
        toss=query(f"SELECT COALESCE(toss_decision,'Not recorded') decision, COUNT(*) matches FROM matches m {where} GROUP BY 1 ORDER BY matches DESC",season_args)
        fig=px.pie(toss,names="decision",values="matches",hole=.62,color_discrete_sequence=[ACCENT,TEAL,"#aebbc9"])
        st.plotly_chart(fig,use_container_width=True)
    left,right=st.columns(2)
    with left:
        st.subheader("Most successful teams")
        winners=query(f"SELECT match_winner team, COUNT(*) wins FROM matches m {where} AND match_winner IS NOT NULL GROUP BY match_winner ORDER BY wins DESC LIMIT 12",season_args)
        fig=px.bar(winners.sort_values("wins"),x="wins",y="team",orientation="h",labels={"wins":"Wins","team":""},color_discrete_sequence=[TEAL])
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("How matches were won")
        margins=query(f"""
          SELECT CASE WHEN won_by_runs IS NOT NULL THEN 'Won by runs'
                      WHEN won_by_wickets IS NOT NULL THEN 'Won by wickets'
                      WHEN outcome_method IS NOT NULL THEN 'Method-adjusted'
                      ELSE 'Other / no result' END result_type, COUNT(*) matches
          FROM matches m {where} GROUP BY 1 ORDER BY matches DESC
        """,season_args)
        fig=px.pie(margins,names="result_type",values="matches",hole=.62,color_discrete_sequence=[ACCENT,TEAL,"#aebbc9","#d7a75b"])
        st.plotly_chart(fig,use_container_width=True)
    st.subheader("Latest matches in the selected scope")
    recent=query(f"""
      SELECT match_date,season,team_1,team_2,toss_winner,toss_decision,match_winner,
             won_by_runs,won_by_wickets,player_of_match,venue
      FROM matches m {where}
      ORDER BY TRY_CAST(match_date AS DATE) DESC,match_id DESC LIMIT 15
    """,season_args)
    st.dataframe(recent,use_container_width=True,hide_index=True)
    st.caption("This first release reads only the processed matches table. Delivery, innings and player analytics can be added as their processed tables become available.")
