import pandas as pd, numpy as np
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601")
ny=x.index.tz_convert("America/New_York"); x["d"]=ny.date; x["m"]=ny.hour*60+ny.minute
T=pd.read_csv("runs/research/nm_exit_fixes_base_trades.csv"); E=T[T.why=="end of day"].copy()
E["d"]=pd.to_datetime(E.exit_t,utc=True).dt.tz_convert("America/New_York").dt.date
g=x[(x.m>=930)&(x.m<960)].groupby("d")
last=g.close.last(); lastm=g.m.last()
def px(mm):  # 1-min close of the bar ending at minute mm (bars stamped at start -> bar mm-1)
    return x[x.m==mm-1].groupby("d").close.last()
E=E[E.d.map(lastm)==959]   # full sessions only
print("end-of-day trades, full sessions:",len(E),"of",len(T),"all trades; per year",round(len(E)/10.9,1))
NDX=25300.0
rows=[]
for lab,mm in (("15:58",958),("15:55",955),("15:50",950),("15:45",945)):
    p=E.d.map(px(mm)); c=E.d.map(last); r=((c/p-1)*E.side*1e4).dropna()
    yr=pd.to_datetime(E.loc[r.index,"d"]).dt.year
    def s(v): return f"{v.mean():+.2f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+.1f} n {len(v)}"
    h1=r[yr<2021]; h2=r[yr>=2021]
    print(f"leave at {lab}: last-minutes move in the position's favour {s(r)} | 2016-20 {s(h1)} | 2021-26 {s(h2)} | = {r.mean()/1e4*NDX:+.1f} pts at {NDX:.0f}; h1 {h1.mean()/1e4*NDX:+.1f} h2 {h2.mean()/1e4*NDX:+.1f}; abs move median {r.abs().median()/1e4*NDX:.1f} pts; by year "+" ".join(f"{y}:{v:+.1f}" for y,v in r.groupby(yr).mean().items()))
