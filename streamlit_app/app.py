import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st
from src.config import DATABASE_PATH
from src.database.connection import get_connection
from src.ingestion.prebuilt_database import install_prebuilt_database
from src.ingestion.refresh_database import refresh_database

st.set_page_config(page_title="IPL Data Analytics", page_icon="🏏", layout="wide")
st.title("🏏 IPL Data Analytics")
st.caption("Ball-by-ball insights from Cricsheet, Python and DuckDB.")


@st.cache_data(ttl=300)
def query(sql, args=None):
    con = get_connection(read_only=True)
    try:
        return con.execute(sql, args or []).df()
    finally:
        con.close()


if not DATABASE_PATH.exists():
    st.info("Setting up the ready-made IPL database. No match-by-match processing is needed on your computer.")
    with st.spinner("Downloading and verifying the prebuilt IPL database..."):
        try:
            install_prebuilt_database()
            st.success("Prebuilt database installed.")
            st.cache_data.clear()
            st.rerun()
        except Exception as exc:
            st.error(f"Could not install the prebuilt database: {exc}")
            st.info("Please check your internet connection. If this is a new project release, the database may still be publishing.")
            st.stop()

with st.sidebar:
    st.header("Data management")
    if st.button("↻ Refresh Cricsheet data", use_container_width=True):
        with st.spinner("Downloading the latest archive and checking match changes..."):
            try:
                result = refresh_database(force_download=True)
                st.cache_data.clear()
                st.success(
                    f"Updated: {result['inserted_or_updated']}; "
                    f"unchanged: {result['unchanged']}; removed: {result['removed']}."
                )
            except Exception as exc:
                st.error(f"Refresh failed: {exc}")
    st.caption("The ready-made database is used on first launch. Refresh checks Cricsheet for later changes.")

seasons = query(
    "SELECT DISTINCT season FROM matches WHERE season IS NOT NULL "
    "ORDER BY TRY_CAST(season AS INTEGER) DESC"
).season.tolist()
season = st.sidebar.selectbox("Season", ["All seasons"] + seasons)
clause = "" if season == "All seasons" else " WHERE season=?"
args = [] if season == "All seasons" else [season]
summary = query(
    "SELECT COUNT(*) matches, COUNT(DISTINCT season) seasons, "
    "COUNT(DISTINCT venue) venues FROM matches" + clause,
    args,
).iloc[0]
a, b, c = st.columns(3)
a.metric("Matches", int(summary.matches))
b.metric("Seasons", int(summary.seasons))
c.metric("Venues", int(summary.venues))

st.subheader("Matches by season")
frame = query(
    "SELECT season, COUNT(*) matches FROM matches GROUP BY season "
    "ORDER BY TRY_CAST(season AS INTEGER)"
)
st.bar_chart(frame.set_index("season"))

st.subheader("Team wins")
sql = "SELECT winner, COUNT(*) wins FROM matches WHERE winner IS NOT NULL"
if season != "All seasons":
    sql += " AND season=?"
sql += " GROUP BY winner ORDER BY wins DESC"
frame = query(sql, args)
st.bar_chart(frame.set_index("winner"))

st.subheader("Top run scorers")
sql = """SELECT d.batter, SUM(d.batter_runs) runs,
COUNT(*) FILTER(WHERE d.extras_runs=0) balls,
COUNT(*) FILTER(WHERE d.is_four) fours,
COUNT(*) FILTER(WHERE d.is_six) sixes,
ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE d.extras_runs=0),0),2) strike_rate
FROM deliveries d JOIN matches m USING(match_id)"""
if season != "All seasons":
    sql += " WHERE m.season=?"
sql += " GROUP BY d.batter ORDER BY runs DESC LIMIT 15"
st.dataframe(query(sql, args), use_container_width=True, hide_index=True)

st.subheader("Dismissal types")
sql = """SELECT w.dismissal_kind, COUNT(*) wickets FROM wickets w
JOIN matches m USING(match_id)"""
if season != "All seasons":
    sql += " WHERE m.season=?"
sql += " GROUP BY w.dismissal_kind ORDER BY wickets DESC"
frame = query(sql, args)
st.bar_chart(frame.set_index("dismissal_kind"))

st.subheader("Recent matches")
st.dataframe(
    query(
        "SELECT match_date, season, city, venue, toss_winner, winner FROM matches"
        + clause + " ORDER BY match_date DESC LIMIT 25",
        args,
    ),
    use_container_width=True,
    hide_index=True,
)
