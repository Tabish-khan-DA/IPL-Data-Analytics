import pandas as pd

def batting_metrics(df):
    if df.empty: return pd.DataFrame(columns=['batter','runs','balls','fours','sixes','strike_rate'])
    out=df.groupby('batter').agg(runs=('batter_runs','sum'),balls=('batter_runs','size'),fours=('is_four','sum'),sixes=('is_six','sum')).reset_index(); out['strike_rate']=(100*out.runs/out.balls.replace(0,pd.NA)).round(2); return out.sort_values('runs',ascending=False)
