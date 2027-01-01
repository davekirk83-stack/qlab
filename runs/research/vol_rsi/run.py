import pandas as pd, numpy as np
def ld(n):
    d=pd.read_csv(f"data_hist/{n}_yahoo.csv",index_col=0); d=d[pd.to_datetime(d.index,errors="coerce").notna()]; d.index=pd.to_datetime(d.index)
    return pd.to_numeric(d["Adj Close"] if "Adj Close" in d else d["Close"],errors="coerce").dropna()
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); w=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/w)
q=ld("QQQ").pct_change()
def st(v): return f"{v.mean()*1e4:+7.1f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f} n {len(v):4d} win {(v>0).mean():.0%}" if len(v)>5 else f"n {len(v)}"
for nm in ("VIXM","VIXY"):
    c=ld(nm); r=c.pct_change().shift(-1)
    print(f"\n{nm} {c.index[0].date()} to {c.index[-1].date()}; always long one day: build {st(r[:'2018'].dropna())} | judged {st(r['2019':].dropna())}")
    pos=0
    for n in (2,3,5,7):
        R=rsi(c,n)
        for X in (30,50,70):
            s=(R.shift(1)<X)&(R>=X); t=(r[s]-0.001).dropna(); b=t[:'2018']; j=t['2019':]
            pos+= j.mean()>0
            qq=q.reindex(t.index+pd.offsets.BDay(1)) if False else q.shift(-1).reindex(t.index)
            print(f" RSI{n} up through {X}: build {st(b)} | judged {st(j)} | all {st(t)} | per yr {len(t)/((c.index[-1]-c.index[0]).days/365.25):.0f} | US Tech 100 fell on {(qq<0).mean():.0%} of trade days, corr {t.corr(qq):+.2f}")
    print(f" cells positive in judged period: {pos} of 12")
