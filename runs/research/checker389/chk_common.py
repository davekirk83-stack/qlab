import pandas as pd, numpy as np, os, pickle
R='/home/claude/qlab/'
CACHE='/tmp/claude-0/-home-claude-qlab/e9e8b055-c291-5ab7-bd4d-297976f2830c/scratchpad/px.pkl'
def load():
    if os.path.exists(CACHE): return pickle.load(open(CACHE,'rb'))
    mem=pd.read_csv(R+'data_stocks_sp500_membership.csv',parse_dates=['start_date','end_date'])
    C={};V={}
    for t in sorted(mem.ticker.unique()):
        f=R+f'data_stocks/{t}.csv.gz'
        if not os.path.exists(f): continue
        d=pd.read_csv(f,parse_dates=['Date']).drop_duplicates('Date').set_index('Date').sort_index()
        C[t]=d.Close; V[t]=d.Volume
    C=pd.DataFrame(C); V=pd.DataFrame(V)
    pickle.dump((mem,C,V),open(CACHE,'wb'))
    return mem,C,V
def member_mask(mem,dates,cols):
    M=pd.DataFrame(False,index=dates,columns=cols)
    for t,s,e in mem[['ticker','start_date','end_date']].itertuples(index=False):
        if t not in M.columns: continue
        e=e if pd.notna(e) else pd.Timestamp('2100-01-01')
        M.loc[(M.index>=s)&(M.index<=e),t]=True   # end inclusive? ambiguity
    return M
