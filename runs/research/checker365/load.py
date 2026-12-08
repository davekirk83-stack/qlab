import pandas as pd, numpy as np, glob, os
R='/home/claude/qlab/'
cl={};vo={}
for f in glob.glob(R+'data_stocks/*.csv.gz'):
    t=os.path.basename(f)[:-7]
    d=pd.read_csv(f,usecols=['Date','Close','Volume'],index_col=0,parse_dates=True)
    d=d[~d.index.duplicated()]
    cl[t]=d.Close; vo[t]=d.Volume
C=pd.DataFrame(cl).sort_index(); V=pd.DataFrame(vo).sort_index()
cnt=C.notna().sum(axis=1); mx=cnt.max()
ok=cnt>mx/2
print(mx, ok.sum(), len(C))
C=C[ok];V=V[ok]
m=pd.read_csv(R+'data_stocks_sp500_membership.csv',parse_dates=['start_date','end_date'])
M=pd.DataFrame(False,index=C.index,columns=C.columns)
for t,s,e in m.itertuples(index=False):
    if t in M.columns:
        M.loc[(M.index>=s)&((M.index<e) if pd.notna(e) else True),t]=True
C.to_pickle('C.pkl');V.to_pickle('V.pkl');M.to_pickle('M.pkl')
print(C.shape, M.sum(axis=1).describe())
