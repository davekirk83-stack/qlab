import pandas as pd, numpy as np, glob, os
def daily(f):
    x=pd.read_csv(f); x.index=pd.to_datetime(x.t,unit="ms",utc=True); return x.resample("1D").agg({"o":"first","h":"max","l":"min","c":"last"}).dropna()
rows=[]; R={}
for f in sorted(glob.glob("data_binance/*USDT_5m.csv.gz")):
    coin=os.path.basename(f).split("USDT")[0]; d=daily(f)
    if len(d)<400: continue
    hh=d.h.rolling(55).max().shift(1); ll=d.l.rolling(20).min().shift(1); ma=d.c.rolling(200).mean()
    for filt in (False,True):
        pos=False; e=None; t0=None
        for t,(c,h_,l_,m) in zip(d.index,zip(d.c,hh,ll,ma)):
            if not pos and h_==h_ and c>h_ and (not filt or (m==m and c>m)): pos=True; e=c; t0=t
            elif pos and l_==l_ and c<l_: rows.append((coin,filt,t0,t,(c/e-1)*100-0.2)); pos=False
T=pd.DataFrame(rows,columns=["coin","filt","t0","t1","ret"])
def st(v): return f"n {len(v):3d} mean {v.mean():+6.1f}% median {v.median():+5.1f}% win {(v>0).mean():.0%} sum {v.sum():+6.0f}% t {v.mean()/v.std()*np.sqrt(len(v)):+.1f}" if len(v)>3 else f"n {len(v)}"
for filt in (False,True):
    g=T[T.filt==filt]; y=g.t0.dt.year
    print(f"Donchian 55 in / 20 out, long only, 20bp round trip, {'with' if filt else 'no'} 200-day filter; coins {g.coin.nunique()}")
    print("  all",st(g.ret)); 
    for yy in sorted(y.unique()): print(f"  {yy}: {st(g.ret[y==yy])}")
    print("  by coin:"," ".join(f"{c}:{v.sum():+.0f}%" for c,v in g.groupby('coin').ret)); print("  without the 5 best trades: sum",round(g.ret.sort_values().iloc[:-5].sum()),"%")
