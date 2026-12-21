import sys; sys.path.insert(0,'/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker402')
from core import *
t=pd.read_pickle("TT.pkl")
def dcl(s):
    bd=s.net.groupby(s.entry).mean(); return bd.mean()/bd.std()*np.sqrt(len(bd))
# top 1%
q=t.net.quantile(.99); top=t[t.net>=q]
print("top1% trades",len(top),"distinct dates",top.entry.nunique(),"by year",top.entry.dt.year.value_counts().sort_index().to_dict())
print("top dates:",top.entry.value_counts().head(8).to_dict())
# ATR terciles
t["aq"]=pd.qcut(t.atr,4,labels=False)
for q_,g in t.groupby("aq"):
    for col,dv in [("key",-1),("ma",0)]:
        u=g[g[col]==1].net; d=g[g[col]==dv].net
        print(f"ATR quartile {q_} {col}: UP {u.mean()*1e4:6.1f} n{len(u)}  DOWN {d.mean()*1e4:6.1f} n{len(d)}")
# per-date diff: dates with both states present
for col,dv in [("key",-1),("ma",0)]:
    a=t[t[col]==1].groupby("entry").net.mean(); b=t[t[col]==dv].groupby("entry").net.mean()
    j=pd.concat([a,b],axis=1,keys=["u","d"]).dropna(); df=j.d-j.u
    print(col,"same-date DOWN-UP bp",round(df.mean()*1e4,1),"t",round(df.mean()/df.std()*np.sqrt(len(df)),2),"n dates",len(df))
# holiday checks
print("prevgap dist",t.prevgap.value_counts().sort_index().to_dict()); print("nights dist",t.nights.value_counts().sort_index().to_dict())
for lab,s in [("clean Fri-Mon-Tue",t[(t.prevgap==3)&(t.nights==1)]),("irregular",t[(t.prevgap!=3)|(t.nights!=1)])]:
    for col,dv in [("key",-1),("ma",0)]:
        print(lab,col,"UP",round(s[s[col]==1].net.mean()*1e4,1),len(s[s[col]==1]),"DOWN",round(s[s[col]==dv].net.mean()*1e4,1),len(s[s[col]==dv]))
# lag 2 look-ahead test
t2=build("TT",lag=2)
for col,dv in [("key",-1),("ma",0)]:
    print("state lagged 2 days",col,"UP",round(t2[t2[col]==1].net.mean()*1e4,1),"DOWN",round(t2[t2[col]==dv].net.mean()*1e4,1))
# does same-day state (lookahead) change? state at entry close
t0=build("TT",lag=0)
for col,dv in [("key",-1),("ma",0)]:
    print("state at entry close (lag0)",col,"UP",round(t0[t0[col]==1].net.mean()*1e4,1),"DOWN",round(t0[t0[col]==dv].net.mean()*1e4,1))
# neutral-state trades
print("key==0 trades",(t.key==0).sum(), "ma nan",t.ma.isna().sum())
# unfiltered vs skip-DOWN per market %/yr
yrs=26.92
print("TT %/yr per mkt unfiltered",round(t.net.sum()/16/yrs*100,2),"skip KEY DOWN",round(t[t.key!=-1].net.sum()/16/yrs*100,2),"DOWN only",round(t[t.key==-1].net.sum()/16/yrs*100,2))
# per market DOWN-UP sign
r=t.groupby("mkt").apply(lambda g: pd.Series(dict(up=g[g.ma==1].net.mean()*1e4,dn=g[g.ma==0].net.mean()*1e4,kup=g[g.key==1].net.mean()*1e4,kdn=g[g.key==-1].net.mean()*1e4)))
print(r.round(1)); print("markets DOWN>UP: ma",(r.dn>r.up).sum(),"key",(r.kdn>r.kup).sum())
# yearly for ma<200 pooled
y=t[t.ma==0].groupby(t.entry.dt.year).net.agg(["mean","count"]); y["mean"]*=1e4; print(y.round(1).T.to_string())
