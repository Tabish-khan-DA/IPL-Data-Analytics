import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import streamlit as st
from src.config import DATABASE_PATH
from src.database.connection import get_connection
from src.database.schema import initialize_schema
from src.ingestion.refresh_database import refresh_database
st.set_page_config(page_title='IPL Data Analytics',page_icon='🏏',layout='wide')
st.title('🏏 IPL Data Analytics'); st.caption('Ball-by-ball insights from Cricsheet, Python and DuckDB.')
@st.cache_data(ttl=300)
def query(sql,args=None):
 c=get_connection(read_only=True)
 try: return c.execute(sql,args or []).df()
 finally: c.close()
if not DATABASE_PATH.exists():
 st.info('First launch downloads and processes the Cricsheet IPL JSON archive.');
 if st.button('Build database'):
  with st.spinner('Downloading and ingesting matches...'):
   try: st.write(refresh_database()); st.cache_data.clear(); st.rerun()
   except Exception as e: st.error(str(e))
 st.stop()
with st.sidebar:
 st.header('Data management')
 if st.button('Refresh Cricsheet data',use_container_width=True):
  with st.spinner('Checking for changed match files...'):
   try: st.success(refresh_database(force_download=True)); st.cache_data.clear()
   except Exception as e: st.error(str(e))
seasons=query('SELECT DISTINCT season FROM matches ORDER BY season DESC').season.tolist(); season=st.sidebar.selectbox('Season',['All']+seasons); clause='' if season=='All' else ' WHERE season=?'; args=[] if season=='All' else [season]
summary=query('SELECT COUNT(*) matches,COUNT(DISTINCT season) seasons,COUNT(DISTINCT venue) venues FROM matches'+clause,args).iloc[0]
a,b,c=st.columns(3); a.metric('Matches',int(summary.matches)); b.metric('Seasons',int(summary.seasons)); c.metric('Venues',int(summary.venues))
st.subheader('Matches by season'); x=query('SELECT season,COUNT(*) matches FROM matches GROUP BY season ORDER BY TRY_CAST(season AS INTEGER)'); st.bar_chart(x.set_index('season'))
st.subheader('Team wins'); x=query('SELECT winner,COUNT(*) wins FROM matches WHERE winner IS NOT NULL'+(' AND season=?' if season!='All' else '')+' GROUP BY winner ORDER BY wins DESC',args); st.bar_chart(x.set_index('winner'))
st.subheader('Top run scorers'); x=query('SELECT d.batter,SUM(d.batter_runs) runs,COUNT(*) FILTER(WHERE d.extras_runs=0) balls,COUNT(*) FILTER(WHERE d.is_four) fours,COUNT(*) FILTER(WHERE d.is_six) sixes,ROUND(100.0*SUM(d.batter_runs)/NULLIF(COUNT(*) FILTER(WHERE d.extras_runs=0),0),2) strike_rate FROM deliveries d JOIN matches m USING(match_id)'+(' WHERE m.season=?' if season!='All' else '')+' GROUP BY d.batter ORDER BY runs DESC LIMIT 15',args); st.dataframe(x,use_container_width=True,hide_index=True)
st.subheader('Dismissals'); x=query('SELECT dismissal_kind,COUNT(*) wickets FROM wickets w JOIN matches m USING(match_id)'+(' WHERE m.season=?' if season!='All' else '')+' GROUP BY dismissal_kind ORDER BY wickets DESC',args); st.bar_chart(x.set_index('dismissal_kind'))
st.subheader('Recent matches'); st.dataframe(query('SELECT match_date,season,city,venue,toss_winner,winner FROM matches'+clause+' ORDER BY match_date DESC LIMIT 25',args),use_container_width=True,hide_index=True)
