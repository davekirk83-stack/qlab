import warnings; warnings.filterwarnings("ignore")
from base import *
def al(s): return s.reindex(bc.index.union(s.index)).ffill().reindex(bc.index)
nd=ndx.close; ndraw=tri(nd>nd.rolling(200).mean(),nd<=nd.rolling(200).mean())
for ns in (0,1):
    S=B[["rsi14_rev","funding","vix_rev"]].sum(1)+al(ndraw.shift(ns)); r=bc.pct_change(); pos=(S>0).shift(1).fillna(False).astype(float); x=(r*pos-pos.diff().abs().fillna(0)*0.001).loc["2017":"2026"]; eq=(1+x).cumprod(); dd=eq/eq.cummax()-1
    print("ndx lag",ns,"maxDD",dd.min(),"trough",dd.idxmin().date(),"peak",eq.loc[:dd.idxmin()].idxmax().date()); print("  yearly:",((1+x).groupby(x.index.year).prod()-1).round(2).to_dict()); print("  worst days:",x.nsmallest(4).round(3).to_dict())
print("hold yearly",((1+bc.pct_change().loc['2017':'2026']).groupby(bc.loc['2017':'2026'].index.year).prod()-1).round(2).to_dict())
print("\nnetliq lookback grid (lag0): lb, t 22-26, t H1, t H2")
for lb in (20,30,40,45,50,55,60,65,70,75,80,90,100,110,130):
    v,_=netliq(lb); print(lb, *[round(nwt(v.loc[a:b],fs.loc[a:b],20)[1],2) for a,b in (("2022","2026"),("2022-01-01","2024-06-30"),("2024-07-01","2026"),("2013","2021"))])
