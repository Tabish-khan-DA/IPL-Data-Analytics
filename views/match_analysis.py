"""Match-level exploration using only the processed matches table."""

import pandas as pd
import streamlit as st

from streamlit_app.services.data_access import query


MATCH_COLUMNS = """
    match_id,
    team_1,
    team_2,
    match_date,
    season,
    match_type,
    venue,
    city,
    toss_winner,
    toss_decision,
    match_winner,
    won_by_runs,
    won_by_wickets,
    outcome_method,
    outcome_result,
    player_of_match
"""


def display_value(value: object) -> str:
    """Return a readable value for nullable match fields."""
    return str(value) if pd.notna(value) and str(value).strip() else "Not recorded"


def render() -> None:
    """Render filters, results and details for individual IPL matches."""
    st.title("Match Analysis")
    st.caption(
        "Filter the match register and inspect individual match details."
    )

    matches = query(f"SELECT {MATCH_COLUMNS} FROM matches")

    if matches.empty:
        st.warning("The processed matches table contains no records.")
        return

    seasons = sorted(
        matches["season"].dropna().unique().tolist(),
        reverse=True,
    )
    teams = sorted(
        set(matches["team_1"].dropna()).union(matches["team_2"].dropna())
    )
    venues = sorted(matches["venue"].dropna().unique().tolist())

    filter_columns = st.columns(3)
    with filter_columns[0]:
        selected_season = st.selectbox(
            "Season",
            ["All seasons"] + seasons,
            format_func=str,
        )
    with filter_columns[1]:
        selected_team = st.selectbox("Franchise", ["All teams"] + teams)
    with filter_columns[2]:
        selected_venue = st.selectbox("Venue", ["All venues"] + venues)

    filtered = matches.copy()

    if selected_season != "All seasons":
        filtered = filtered[filtered["season"] == selected_season]

    if selected_team != "All teams":
        filtered = filtered[
            filtered["team_1"].eq(selected_team)
            | filtered["team_2"].eq(selected_team)
        ]

    if selected_venue != "All venues":
        filtered = filtered[filtered["venue"].eq(selected_venue)]

    outcome_filter = st.selectbox(
        "Result",
        ["All results", "Decided", "Tie", "No result"],
    )
    outcome_result = (
        filtered["outcome_result"].fillna("").str.lower().str.strip()
    )

    if outcome_filter == "Decided":
        filtered = filtered[filtered["match_winner"].notna()]
    elif outcome_filter == "Tie":
        filtered = filtered[outcome_result.eq("tie")]
    elif outcome_filter == "No result":
        filtered = filtered[outcome_result.eq("no result")]

    st.metric("Matching fixtures", f"{len(filtered):,}")

    if filtered.empty:
        st.info("No matches match the selected filters.")
        return

    display_columns = [
        "match_date",
        "season",
        "team_1",
        "team_2",
        "venue",
        "match_winner",
        "won_by_runs",
        "won_by_wickets",
        "player_of_match",
    ]
    st.dataframe(
        filtered[display_columns].sort_values(
            "match_date",
            ascending=False,
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    st.subheader("Match details")

    match_ids = filtered.sort_values(
        "match_date",
        ascending=False,
    )["match_id"].astype(str).tolist()

    selected_match_id = st.selectbox(
        "Select a match",
        match_ids,
        format_func=lambda match_id: (
            lambda match: (
                f"{match['match_date']} · {match['team_1']} vs "
                f"{match['team_2']} · {display_value(match['venue'])}"
            )
        )(filtered.loc[filtered["match_id"].astype(str).eq(match_id)].iloc[0]),
    )

    selected_match = filtered.loc[
        filtered["match_id"].astype(str).eq(selected_match_id)
    ].iloc[0]

    st.markdown(
        f"### {selected_match['team_1']} vs {selected_match['team_2']}"
    )
    detail_columns = st.columns(3)
    detail_columns[0].metric("Date", display_value(selected_match["match_date"]))
    detail_columns[1].metric("Venue", display_value(selected_match["venue"]))
    detail_columns[2].metric("Winner", display_value(selected_match["match_winner"]))

    left, right = st.columns(2)
    with left:
        st.write("**Toss winner**")
        st.write(display_value(selected_match["toss_winner"]))
        st.write("**Toss decision**")
        st.write(display_value(selected_match["toss_decision"]))
    with right:
        st.write("**Result margin**")
        if pd.notna(selected_match["won_by_runs"]):
            st.write(f"Won by {int(selected_match['won_by_runs'])} runs")
        elif pd.notna(selected_match["won_by_wickets"]):
            st.write(f"Won by {int(selected_match['won_by_wickets'])} wickets")
        else:
            st.write(display_value(selected_match["outcome_result"]))

    st.write(
        "**Player of the match:** "
        f"{display_value(selected_match['player_of_match'])}"
    )
