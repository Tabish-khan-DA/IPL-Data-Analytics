from datetime import date
from src.config import RAW_DIR
from src.database.connection import get_connection
from src.database.schema import initialize_schema
from src.ingestion.download_data import download_ipl_json_archive
from src.ingestion.detect_updates import inspect_archive

def _date(v):
    try: return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError: return None

def ingest_match(con,mid,item):
    p=item['payload']; info=p['info']; meta=p.get('meta',{}); outcome=info.get('outcome',{}); by=outcome.get('by',{}); toss=info.get('toss',{})
    con.execute('BEGIN TRANSACTION')
    try:
        for table in ('wicket_fielders','wickets','delivery_extras','deliveries','innings','match_players','match_officials','player_of_match','ingestion_manifest','matches'): con.execute(f'DELETE FROM {table} WHERE match_id=?',[mid])
        con.execute('INSERT INTO matches VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[mid,item['name'],item['sha256'],meta.get('data_version'),meta.get('revision'),str(info.get('season')) if info.get('season') is not None else None,info.get('match_type'),info.get('gender'),info.get('city'),info.get('venue'),_date((info.get('dates') or [None])[0]),info.get('balls_per_over'),info.get('team_type'),toss.get('winner'),toss.get('decision'),outcome.get('winner'),next(iter(by),None),next(iter(by.values()),None),outcome.get('method'),info.get('overs')])
        for team,players in info.get('players',{}).items():
            for player in players: con.execute('INSERT INTO match_players VALUES (?,?,?,?)',[mid,team,player,None])
        for role,names in info.get('officials',{}).items():
            for name in names: con.execute('INSERT INTO match_officials VALUES (?,?,?)',[mid,role,name])
        for player in info.get('player_of_match',[]): con.execute('INSERT INTO player_of_match VALUES (?,?)',[mid,player])
        for ix,inn in enumerate(p.get('innings',[]),1):
            target=inn.get('target',{}); con.execute('INSERT INTO innings VALUES (?,?,?,?,?,?)',[mid,ix,inn.get('team'),bool(inn.get('super_over',False)),target.get('runs'),target.get('overs')]); seq=0
            for over in inn.get('overs',[]):
                for ball,d in enumerate(over.get('deliveries',[]),1):
                    seq+=1; runs=d.get('runs',{}); br=int(runs.get('batter',0)); er=int(runs.get('extras',0)); tr=int(runs.get('total',br+er))
                    con.execute('INSERT INTO deliveries VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[mid,ix,seq,int(over.get('over',0)),ball,d.get('batter'),d.get('bowler'),d.get('non_striker'),br,er,tr,br in (4,6),br==4,br==6])
                    for kind,amount in d.get('extras',{}).items(): con.execute('INSERT INTO delivery_extras VALUES (?,?,?,?,?)',[mid,ix,seq,kind,int(amount)])
                    for wi,w in enumerate(d.get('wickets',[]),1):
                        con.execute('INSERT INTO wickets VALUES (?,?,?,?,?,?)',[mid,ix,seq,wi,w.get('player_out'),w.get('kind')])
                        for f in w.get('fielders',[]):
                            name=f if isinstance(f,str) else f.get('name')
                            if name: con.execute('INSERT INTO wicket_fielders VALUES (?,?,?,?,?)',[mid,ix,seq,wi,name])
        con.execute('INSERT INTO ingestion_manifest(match_id,source_file,source_sha256,source_revision) VALUES (?,?,?,?)',[mid,item['name'],item['sha256'],meta.get('revision')]); con.execute('COMMIT')
    except Exception: con.execute('ROLLBACK'); raise

def refresh_database(force_download=False):
    archive=download_ipl_json_archive(RAW_DIR,force=force_download); incoming=inspect_archive(archive); con=get_connection()
    try:
        initialize_schema(con); known=dict(con.execute('SELECT match_id,source_sha256 FROM ingestion_manifest').fetchall()); changed=[m for m,v in incoming.items() if known.get(m)!=v['sha256']]; removed=set(known)-set(incoming)
        for mid in changed: ingest_match(con,mid,incoming[mid])
        for mid in removed:
            for table in ('wicket_fielders','wickets','delivery_extras','deliveries','innings','match_players','match_officials','player_of_match','ingestion_manifest','matches'): con.execute(f'DELETE FROM {table} WHERE match_id=?',[mid])
        return {'archive_matches':len(incoming),'inserted_or_updated':len(changed),'unchanged':len(incoming)-len(changed),'removed':len(removed)}
    finally: con.close()
