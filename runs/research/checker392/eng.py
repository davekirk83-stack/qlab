import numpy as np, pandas as pd
BID=[(0.15,0.30),(0.25,0.05),(0.30,-0.25),(0.30,-0.55)]
CAP=48; STOP=0.05; COOL=6*3600
SYMS={'USATECHIDXUSD':2.2,'USA500IDXUSD':0.7,'GBRIDXGBP':4.0,'GBPUSD':0.00018,'USDJPY':0.018,
      'USA30IDXUSD':5.3,'DEUIDXEUR':5.5,'XAUUSD':0.44,'EURUSD':0.00015,'AUDUSD':0.00015}
FOUND=['USATECHIDXUSD','USA500IDXUSD','GBRIDXGBP','GBPUSD','USDJPY']
UNSEEN=['USA30IDXUSD','DEUIDXEUR','XAUUSD','EURUSD','AUDUSD']
NAME={'USATECHIDXUSD':'USTech','USA500IDXUSD':'US500','GBRIDXGBP':'FTSE','GBPUSD':'GBPUSD','USDJPY':'USDJPY',
      'USA30IDXUSD':'WallSt','DEUIDXEUR':'DAX','XAUUSD':'Gold','EURUSD':'EURUSD','AUDUSD':'AUDUSD'}
D='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker392/'
_c={}
def bars(sym):
    if sym not in _c: _c[sym]=pd.read_pickle(D+f'b15_{sym}.pkl')
    return _c[sym]
def indic(O,H,L,C):
    pc=np.roll(C,1); pc[0]=C[0]
    tr=np.maximum(H-L,np.maximum(np.abs(H-pc),np.abs(L-pc)))
    a=pd.Series(tr).rolling(14).mean().bfill().values
    ema=pd.Series(C).ewm(span=20,adjust=False).mean().values
    lo=ema-2*a; hi=ema+2*a
    inside=((C<=hi)&(C>=lo)).astype(float)
    con=pd.Series(inside).rolling(50).mean()
    thr=con.expanding(500).median()
    allow=(con>thr).values
    return ema,lo,hi,a,allow
def run(sym, side='L', hours=(21,22,23), spread=None, roll_mult=1.0, roll_block=False, true_short=False):
    """returns DataFrame of episodes. side 'L' long; 'S' short (mirror unless true_short)."""
    b=bars(sym)
    sp=SYMS[sym] if spread is None else spread
    O,H,L,C=(b[c].values.astype(float) for c in ['open','high','low','close'])
    if side=='S':
        if true_short:
            # negate: run long logic on -price is NOT valid for pct; handle by flag below
            pass
        else:
            K=2*H.max(); O,H,L,C=K-O,K-L,K-H,K-C
    ts=b.index
    t=(ts.values.astype('datetime64[s]').astype(np.int64))
    hr=ts.hour.values; tod=hr*60+ts.minute.values
    roll=(tod>=20*60+45)&(tod<=22*60+15)
    hok=np.isin(hr,list(hours)) if hours is not None else np.ones(len(b),bool)
    ema,lo,hi,a,allow=indic(O,H,L,C)
    TS=(side=='S' and true_short)
    n=len(C); units=0.0; cash=0.0; spent=0.0; used=[False]*4; first=-1; cool=None; nr=0; rollfill=False
    out=[]
    def close(i,px,reason):
        nonlocal units,cash,spent,used,first,cool,nr,rollfill
        if TS: res=spent-units*px   # sold units at avg, buy back at px
        else:  res=cash+units*px
        out.append((ts[first],ts[i],res,reason,nr,units,spent,i-first,rollfill))
        units=0.0;cash=0.0;spent=0.0;used=[False]*4;first=-1;cool=t[i];nr=0;rollfill=False
    for i in range(900,n):
        j=i-1
        h=sp/2*(roll_mult if roll[i] else 1.0)
        if not TS:
            if units>0 and ema[j]<H[i]:
                close(i,max(ema[j],O[i])-h,'mid'); continue
            if allow[j] and (cool is None or t[i]>=cool+COOL) and not (roll_block and roll[i]):
                for k,(f,off) in enumerate(BID):
                    if used[k]: continue
                    if units==0 and not hok[i]: break
                    p=lo[j]+off*a[j]
                    if L[i]<p:
                        fp=min(p,O[i])+h
                        if units==0: first=i
                        units+=f/fp; cash-=f; spent+=f; used[k]=True; nr+=1
                        if roll[i]: rollfill=True
            if units>0:
                avg=spent/units
                if L[i]<=avg*(1-STOP): close(i,min(avg*(1-STOP),O[i])-h,'stop')
                elif C[i]<lo[i]-1.5*a[i] or C[i]>hi[i]+1.5*a[i]: close(i,C[i]-h,'break')
                elif i-first>=CAP: close(i,C[i]-h,'cap')
                elif not allow[i]: close(i,C[i]-h,'regime')
        else:
            if units>0 and ema[j]>L[i]:
                close(i,min(ema[j],O[i])+h,'mid'); continue
            if allow[j] and (cool is None or t[i]>=cool+COOL) and not (roll_block and roll[i]):
                for k,(f,off) in enumerate(BID):
                    if used[k]: continue
                    if units==0 and not hok[i]: break
                    p=hi[j]-off*a[j]
                    if H[i]>p:
                        fp=max(p,O[i])-h
                        if units==0: first=i
                        units+=f/fp; spent+=f; used[k]=True; nr+=1
                        if roll[i]: rollfill=True
            if units>0:
                avg=spent/units
                if H[i]>=avg*(1+STOP): close(i,max(avg*(1+STOP),O[i])+h,'stop')
                elif C[i]<lo[i]-1.5*a[i] or C[i]>hi[i]+1.5*a[i]: close(i,C[i]+h,'break')
                elif i-first>=CAP: close(i,C[i]+h,'cap')
                elif not allow[i]: close(i,C[i]+h,'regime')
    df=pd.DataFrame(out,columns=['open','close','res','reason','rungs','units','spent','bars','rollfill'])
    df['sym']=sym; df['side']=side; df['res']*=100
    df['per']=np.where(df.open.dt.year<=2022,'A','B'); df['yr']=df.open.dt.year
    df['pxmove']=df.res/100/df.units   # net price move per unit (price units), sign = profit
    return df
def both(sym,**kw):
    return pd.concat([run(sym,'L',**kw),run(sym,'S',**kw)],ignore_index=True)
def AB(df):
    a=df[df.per=='A'].res.sum(); b_=df[df.per=='B'].res.sum()
    return len(df),a,b_
