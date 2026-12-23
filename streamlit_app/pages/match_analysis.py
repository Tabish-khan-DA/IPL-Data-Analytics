"""Match-level exploration based only on the processed matches table."""
from streamlit_app.common import *

def render():
    page_header("MATCH ANALYSIS","Explore the match record.",
                "Filter IPL matches and inspect teams, toss decisions, results, margins and player-of-the-match awards.")
    cols=st.columns(4)
    with cols[0]:
        teams=query("SELECT DISTINCT team FROM (SELECT team_1 team FROM matches UNION SELECT team_2 team FROM matches) WHERE team IS NOT NULL ORDER BY team").team.tolist()
        team=st.selectbox("TEAM",["All teams"]+teams)
    with cols[1]:
        venues=query("SELECT DISTINCT venue FROM matches WHERE venue IS NOT NULL ORDER BY venue").venue.tolist()
        venue=st.selectbox("VENUE",["All venues"]+venues)
    with cols[2]:
        winners=query("SELECT DISTINCT match_winner FROM matches WHERE match_winner IS NOT NULL ORDER BY match_winner").match_winner.tolist()
        winner=st.selectbox("WINNER",["All winners"]+winners)
    with cols[3]:
        decisions=query("SELECT DISTINCT toss_decision FROM matches WHERE toss_decision IS NOT NULL ORDER BY toss_decision").toss_decision.tolist()
        decision=st.selectbox("TOSS DECISION",["All decisions"]+decisions)

    clauses=["1=1"]; params=[]
    if season!="All seasons":
        clauses.append("CAST(m.season AS VARCHAR)=?"); params.append(season)
    if team!="All teams":
        clauses.append("(m.team_1=? OR m.team_2=?)"); params.extend([team,team])
    if venue!="All venues":
        clauses.append("m.venue=?"); params.append(venue)
    if winner!="All winners":
        clauses.append("m.match_winner=?"); params.append(winner)
    if decision!="All decisions":
        clauses.append("m.toss_decision=?"); params.append(decision)
    where="WHERE "+" AND ".join(clauses)
    result=query(f"""
      SELECT match_id,match_date,season,team_1,team_2,venue,city,toss_winner,toss_decision,
             match_winner,won_by_runs,won_by_wickets,outcome_method,outcome_result,player_of_match
      FROM matches m {where}
      ORDER BY TRY_CAST(match_date AS DATE) DESC,match_id DESC
    """,params)
    distinct_teams=pd.unique(pd.concat([result.team_1,result.team_2]).dropna()).size if not result.empty else 0
    metric_row([
      ("MATCHES FOUND",fmt_int(len(result)),"Matches matching current filters"),
      ("TEAMS",fmt_int(distinct_teams),"Distinct teams in filtered matches"),
      ("VENUES",fmt_int(result.venue.nunique()) if not result.empty else "0","Distinct venues"),
      ("WINNERS",fmt_int(result.match_winner.nunique()) if not result.empty else "0","Distinct recorded winners"),
    ])
    st.subheader("Match records")
    st.dataframe(result,use_container_width=True,hide_index=True,height=520)
    if not result.empty:
        st.subheader("Inspect one match")
        options=result.apply(lambda r:f"{r['match_date']} · {r['team_1']} vs {r['team_2']} · ID {r['match_id']}",axis=1).tolist()
        chosen=st.selectbox("SELECT MATCH",options)
        row=result.iloc[options.index(chosen)]
        st.markdown(f"### {row['team_1']} vs {row['team_2']}")
        detail=st.columns(4)
        detail[0].metric("WINNER",row["match_winner"] or "Not recorded")
        detail[1].metric("PLAYER OF THE MATCH",row["player_of_match"] or "Not recorded")
        detail[2].metric("TOSS WINNER",row["toss_winner"] or "Not recorded")
        detail[3].metric("TOSS DECISION",row["toss_decision"] or "Not recorded")
        if pd.notna(row["won_by_runs"]): margin=f"{int(row['won_by_runs'])} runs"
        elif pd.notna(row["won_by_wickets"]): margin=f"{int(row['won_by_wickets'])} wickets"
        elif pd.notna(row["outcome_method"]): margin=str(row["outcome_method"])
        else: margin=str(row["outcome_result"] or "No margin recorded")
        st.markdown(f"<div class='insight'><b>Result:</b> {row['match_winner'] or 'No winner recorded'} won by {margin}. <b>Venue:</b> {row['venue'] or 'Not recorded'}, {row['city'] or 'city not recorded'}.</div>",unsafe_allow_html=True)
