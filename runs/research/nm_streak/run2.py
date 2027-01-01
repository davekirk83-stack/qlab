import pandas as pd, numpy as np
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601")
x5=x.resample("5min",label="left",closed="left").agg({"close":"last"}).dropna()
ny=x5.index.tz_convert("America/New_York"); x5["m"]=ny.hour*60+ny.minute; x5=x5[(x5.m>=570)&(x5.m<960)]
x5["r"]=x5.close.diff(); x5["d"]=ny[(ny.hour*60+ny.minute>=570)&(ny.hour*60+ny.minute<960)].date
idx=x5.index; pos={t:i for i,t in enumerate(idx)}; C=x5.close.values; Rr=x5.r.values; Dd=x5.d.values
T=pd.read_csv("runs/research/nm_exit_fixes_base_trades.csv"); T["et"]=pd.to_datetime(T.entry_t,utc=True); T["xt"]=pd.to_datetime(T.exit_t,utc=True)
def wait(i0,sign,cap):   # from bar index i0 (the bar whose close is the normal fill), first later bar with sign(r)==sign, same day; cap in bars
    i=i0+1; n=0
    while i<len(C) and Dd[i]==Dd[i0]:
        n+=1
        if Rr[i]*sign>0 or (cap and n>=cap): return i
        i+=1
    return i-1   # end of day: deal at the last bar
def st(v):
    v=pd.Series(v).dropna(); return f"{v.mean():+6.2f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f}" if len(v)>5 and v.std()>0 else "n/a"
rows=[]
for cap in (0,3,6):
    out=[]
    for _,t in T.iterrows():
        ie=pos.get(t.et-pd.Timedelta(minutes=5)); ix=pos.get(t.xt-pd.Timedelta(minutes=5)) if t.why!="end of day" else pos.get(t.xt)
        if ie is None: continue
        if ix is None:
            ix=pos.get(t.xt-pd.Timedelta(minutes=5))
            if ix is None: continue
        s=t.side; base=(C[ix]/C[ie]-1)*s*1e4
        je=wait(ie,-s,cap)            # entry: wait for a bar against the trade
        eg=(C[ie]-C[je])/C[ie]*s*1e4  # entry improvement
        missed= je>=ix
        if t.why=="end of day": xg=0.0; jx=ix
        else:
            jx=wait(ix,s,cap); xg=(C[jx]-C[ix])/C[ix]*s*1e4
        out.append(dict(y=t.et.year,base=base,eg=eg,xg=xg,missed=missed,we=(je-ie)*5,wx=(jx-ix)*5,stop=t.why!="end of day"))
    O=pd.DataFrame(out)
    ent=np.where(O.missed,-O.base,O.eg)               # entries only: missed trade forgoes its result
    ex=O.xg
    both=np.where(O.missed,-O.base,O.eg+O.xg)
    lab={0:"no cap",3:"cap 15m",6:"cap 30m"}[cap]
    for nm,v in (("entries only",ent),("exits only",ex),("both",both)):
        v=pd.Series(v,index=O.index); a=v[O.y<2021]; b=v[O.y>=2021]
        print(f"{lab:8s} {nm:13s}: all {st(v)} n {len(v)} | build {st(a)} | judged {st(b)} | sum {v.sum()/100:+.1f}% over 10.9 yrs = {v.sum()/100/10.9:+.2f}%/yr")
    print(f"   {lab}: base trade mean {O.base.mean():+.2f}bp; missed {O.missed.mean():.1%} of trades (their mean result {O.base[O.missed].mean():+.1f}bp); median entry wait {O.we.median():.0f}m, mean {O.we.mean():.0f}m; stop exits {O.stop.mean():.0%}, mean exit wait {O.wx[O.stop].mean():.0f}m; entry gain on taken {O.eg[~O.missed].mean():+.2f}bp; exit gain on stops {O.xg[O.stop].mean():+.2f}bp")
