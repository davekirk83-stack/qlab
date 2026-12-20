import pandas as pd, glob, os, sys
D='/home/claude/qlab/data_dukas/'
SYMS={'USATECHIDXUSD':2.2,'USA500IDXUSD':0.7,'GBRIDXGBP':4.0,'GBPUSD':0.00018,'USDJPY':0.018,
      'USA30IDXUSD':5.3,'DEUIDXEUR':5.5,'XAUUSD':0.44,'EURUSD':0.00015,'AUDUSD':0.00015}
def load(sym):
    fs=sorted(set(glob.glob(D+sym+'_*1m.csv.gz')+glob.glob(D+sym+'_1m.csv.gz')))
    d=pd.concat([pd.read_csv(f) for f in fs])
    d['ts']=pd.to_datetime(d.ts)
    d=d.drop_duplicates('ts').sort_values('ts').set_index('ts')
    return d,fs
if __name__=='__main__':
    for s in SYMS:
        d,fs=load(s)
        d.to_pickle(f'm1_{s}.pkl')
        b=d.resample('15min',label='left',closed='left').agg({'open':'first','high':'max','low':'min','close':'last','vol':'sum'}).dropna(subset=['open'])
        b.to_pickle(f'b15_{s}.pkl')
        print(s,len(fs),len(d),len(b),d.index[0],d.index[-1],'close first/last/med',d.close.iloc[0],d.close.iloc[-1],d.close.median(),flush=True)
        print('   yearly median',d.close.groupby(d.index.year).median().round(4).to_dict(),flush=True)
