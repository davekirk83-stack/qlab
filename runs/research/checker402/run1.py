import sys; sys.path.insert(0,'/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker402')
from core import *

def clt(y,x,g):
    X=np.column_stack([np.ones(len(x)),x]); b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b
    df=pd.DataFrame(X*e[:,None]); S=df.groupby(g).sum().values; meat=S.T@S; br=np.linalg.inv(X.T@X)
    G=len(S); V=br@meat@br*G/(G-1); return b[1]/np.sqrt(V[1,1])
P=[("2000-09","2000","2009-12-31"),("2010-17","2010","2017-12-31"),("2018-26","2018","2026-12-31")]
def cmp(t,col,lab,y="net"):
    up=t[t[col]==1][y]; dn=t[t[col]==(0 if col=="ma" else -1)][y]
    if len(up)<5 or len(dn)<5: print(lab,"n/a"); return
    se=np.sqrt(up.var()/len(up)+dn.var()/len(dn)); 
    s=t[t[col].isin([1,0 if col=="ma" else -1])]
    tc=clt(s[y].values,(s[col]==1).astype(float).values,s.entry.values.astype("int64"))
    k=1e4 if y=="net" else 1
    print(f"{lab:28s} UP {up.mean()*k:7.2f} (n{len(up):5d}, m/sd {up.mean()/up.std():.3f}) DOWN {dn.mean()*k:7.2f} (n{len(dn):5d}, m/sd {dn.mean()/dn.std():.3f})  t {(up.mean()-dn.mean())/se:6.2f}  t_cl {tc:6.2f}")
for b in sys.argv[1:]:
    t=build(b); t.to_pickle(f"/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker402/{b}.pkl")
    t["r_atr"]=t.net/t.atr
    print("=====",b,"n",len(t),"mean bp",round(t.net.mean()*1e4,2))
    for col in ["key","ma","keyspx"]:
        cmp(t,col,f"{b} {col} pooled")
        for n,a,z in P: cmp(t[(t.entry>=a)&(t.entry<=z)],col,f"  {n}")
        cmp(t[t.mkt.isin(["SPX","NDX"])],col,"  SPX+NDX")
        cmp(t[~t.mkt.isin(["SPX","NDX","DJI","RUT"])],col,"  non-US 12")
        cmp(t,col,"  in ATR units",y="r_atr")
        q=t.net.quantile(0.99); cmp(t[t.net<q],col,"  drop best 1%")
        q1,q2=t.net.quantile(0.01),t.net.quantile(0.99); cmp(t[(t.net<q2)&(t.net>q1)],col,"  drop best&worst 1%")
        yr=t.entry.dt.year; cmp(t[~yr.isin([2008,2009,2020])],col,"  ex 2008-09,2020")
