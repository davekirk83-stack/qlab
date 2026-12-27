import pandas as pd, numpy as np, glob
def oil(s):
    d = pd.concat([pd.read_csv(f, usecols=["ts","open","close"]) for f in sorted(glob.glob(f"data_dukas/{s}_1m.csv.gz")+glob.glob(f"data_dukas/{s}_20*_1m.csv.gz"))])
    d["ts"]=pd.to_datetime(d["ts"]); d=d.drop_duplicates("ts").set_index("ts").sort_index().loc["2020":"2026-11-27"]; return d[d.close>5]
O={"B":oil("BRENTCMDUSD"),"W":oil("LIGHTCMDUSD")}
c=pd.DataFrame({k:v.close for k,v in O.items()}).dropna()   # minutes where both trade
c=c[c.index.dayofweek<5]; lr=np.log(c).diff(); gapmin=c.index.to_series().diff()>pd.Timedelta(minutes=30)
lr_in=lr.where(~gapmin,0.0)                                   # within-session only: moves across any break >30 min removed
m=c[c.index.hour==18]; day=m.groupby(m.index.normalize()).tail(1); idx=day.index
sp=np.log(day.B/day.W); cum_in=(lr_in.B-lr_in.W).cumsum().reindex(idx); gap_part=(sp-sp.iloc[0])-(cum_in-cum_in.iloc[0])
print("biggest one-day spread changes that came across a break (roll candidates):"); g=gap_part.diff().abs().sort_values(ascending=False); print((g.head(8)*100).round(2).to_string()); print("days with break-jump >0.3%:",int((g>0.003).sum()),"of",len(g))
z=(sp-sp.rolling(20).mean())/sp.rolling(20).std(); rows=[];i=20
while i<len(sp)-1:
    if abs(z.iloc[i])>2:
        s=-np.sign(z.iloc[i]); j=i+1
        while j<min(i+5,len(sp)-1) and np.sign(z.iloc[j])==np.sign(z.iloc[i]): j+=1
        rows.append((idx[i], s*(sp.iloc[j]-sp.iloc[i])-0.0012, s*(cum_in.iloc[j]-cum_in.iloc[i])-0.0012, abs(gap_part.diff().iloc[max(i-1,0):i+1]).max())); i=j
    else: i+=1
T=pd.DataFrame(rows,columns=["d","all","insess","trig_gap"]).set_index("d")
for nm,x in (("train",T[:"2023"]),("test",T["2024":])):
    for col in ("all","insess"): v=x[col]; print(nm,col,f"n{len(v)} net {v.mean()*1e4:+.1f}bp t {v.mean()/v.std()*len(v)**.5:+.2f} hit {(v>0).mean():.0%}")
    print(nm,"entries triggered within a day of a >0.3% break-jump:",int((x.trig_gap>0.003).sum()),"of",len(x)," | P&L in-session of the others:",f"{x.insess[x.trig_gap<=0.003].mean()*1e4:+.1f}bp n{(x.trig_gap<=0.003).sum()}")
