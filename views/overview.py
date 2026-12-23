"""Tournament overview built exclusively from the processed matches table."""

import pandas as pd
import plotly.express as px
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


def render() -> None:
    """Render tournament-level summaries from processed match records."""
    st.title("IPL Overview")
    st.caption(
        "A tournament-wide overview of matches, franchises, venues and results."
    )

    matches = query(f"SELECT {MATCH_COLUMNS} FROM matches")

    if matches.empty:
        st.warning("The processed matches table contains no records.")
        return

    total_matches = len(matches)
    seasons = matches["season"].nunique()
    team_count = pd.concat(
        [matches["team_1"], matches["team_2"]],
        ignore_index=True,
    ).nunique(dropna=True)
    venues = matches["venue"].nunique()
    decided_matches = matches["match_winner"].notna().sum()

    metrics = st.columns(4)
    metrics[0].metric("Matches", f"{total_matches:,}")
    metrics[1].metric("Seasons", f"{seasons:,}")
    metrics[2].metric("Franchises", f"{team_count:,}")
    metrics[3].metric("Venues", f"{venues:,}")

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Matches by season")
        season_counts = (
            matches.groupby("season", dropna=False)
            .size()
            .reset_index(name="matches")
            .sort_values("season")
        )
        season_counts["season"] = season_counts["season"].astype("string")
        figure = px.bar(
            season_counts,
            x="season",
            y="matches",
            labels={"season": "Calendar year", "matches": "Matches"},
        )
        st.plotly_chart(figure, use_container_width=True)

    with right:
        st.subheader("Most-used venues")
        venue_counts = (
            matches.groupby("venue", dropna=False)
            .size()
            .reset_index(name="matches")
            .sort_values("matches", ascending=False)
            .head(10)
        )
        figure = px.bar(
            venue_counts.sort_values("matches"),
            x="matches",
            y="venue",
            orientation="h",
            labels={"venue": "", "matches": "Matches"},
        )
        st.plotly_chart(figure, use_container_width=True)

    st.subheader("Match outcomes")
    outcome_result = matches["outcome_result"].fillna("").str.lower().str.strip()
    outcome_labels = pd.Series("Decided", index=matches.index)
    outcome_labels.loc[outcome_result.eq("tie")] = "Tie"
    outcome_labels.loc[outcome_result.eq("no result")] = "No result"
    outcome_counts = (
        outcome_labels.value_counts()
        .rename_axis("result")
        .reset_index(name="matches")
    )
    figure = px.pie(
        outcome_counts,
        names="result",
        values="matches",
        hole=0.55,
    )
    st.plotly_chart(figure, use_container_width=True)

    st.subheader("Latest matches in the dataset")
    latest_matches = matches.sort_values("match_date", ascending=False).head(10)
    display_columns = [
        "match_date",
        "team_1",
        "team_2",
        "venue",
        "match_winner",
        "player_of_match",
    ]
    st.dataframe(
        latest_matches[display_columns],
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        f"{decided_matches:,} matches have a recorded winner. "
        "All figures on this page are calculated from the processed matches table."
    )
