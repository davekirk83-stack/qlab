import pandas as pd, numpy as np, glob
R='/home/claude/qlab-git/'
def rd(f):
    a=pd.read_csv(R+f); a['ts']=pd.to_datetime(a.ts,utc=True).dt.tz_localize(None); return a
def main(): return rd('data_dukas/USATECHIDXUSD_1m.csv.gz')
def fill(): return rd('data_dukas/USATECHIDXUSD_fill_1m.csv.gz')
def merged():
    a=pd.concat([main(),fill()]).drop_duplicates('ts',keep='first').sort_values('ts').reset_index(drop=True); return a
def to5(m):
    g=m.set_index('ts').resample('5min',label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last','vol':'sum'})
    n=m.set_index('ts').open.resample('5min').count()
    g['n']=n
    return g[g.n>0].reset_index()
