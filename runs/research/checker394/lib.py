import numpy as np, pandas as pd
FLOOR={"EURUSD":1.0,"GBPUSD":1.5,"AUDUSD":1.0,"USDJPY":1.0,"USDCHF":2.0,"EURGBP":1.5,"EURCHF":3.0,"AUDNZD":4.0}
ALL=list(FLOOR); COUNT=["EURUSD","GBPUSD","USDCHF","EURGBP","EURCHF"]
def load(p):
    z=np.load(f"{p}.npz"); pip=0.01 if p=="USDJPY" else 0.0001
    idx=pd.to_datetime(z["ts"],unit="s",utc=True); ny=idx.tz_convert("America/New_York")
    mins=(ny.hour*60+ny.minute).values
    roll=(mins>=16*60+55)&(mins<18*60+5)
    half=np.maximum(FLOOR[p]*pip,np.where(roll,5,2)*z["spr"])/2
    df=pd.DataFrame({"mo":z["mo"],"mh":z["mh"],"ml":z["ml"],"mc":z["mc"],"half":half,"nymin":mins},index=idx)
    df["bl"]=df.ml-df.half; df["ah"]=df.mh+df.half
    return df,ny
def bars15(df):
    g=df.resample("15min",label="left",closed="left")
    b=pd.DataFrame({"o":g.mo.first(),"h":g.mh.max(),"l":g.ml.min(),"c":g.mc.last(),"half_o":g.half.first(),"bl":g.bl.min(),"ah":g.ah.max()}).dropna()
    ny=b.index.tz_convert("America/New_York"); b["nymin"]=ny.hour*60+ny.minute
    b["wd"]=ny.weekday; b["year"]=ny.year
    return b
def rsi_atr(b,n=14):
    c=b.c.values; d=np.diff(c,prepend=c[0]); up=np.clip(d,0,None); dn=np.clip(-d,0,None)
    au=pd.Series(up).ewm(alpha=1/n,adjust=False).mean().values; ad=pd.Series(dn).ewm(alpha=1/n,adjust=False).mean().values
    rsi=100-100/(1+au/np.where(ad==0,1e-12,ad))
    pc=np.roll(c,1); pc[0]=c[0]
    tr=np.maximum(b.h.values-b.l.values,np.maximum(abs(b.h.values-pc),abs(b.l.values-pc)))
    atr=pd.Series(tr).ewm(alpha=1/n,adjust=False).mean().values
    return rsi,atr
def inwin(m,s,e): return (m>=s)&(m<e) if s<e else (m>=s)|(m<e)
def run_rsi(b,s,e,flat,stopk=3.0,cost=False,flip=False):
    rsi,atr=rsi_atr(b); o=b.o.values;h=b.h.values;l=b.l.values;ho=b.half_o.values if cost else np.zeros(len(b));bl=b.bl.values if cost else l; ah=b.ah.values if cost else h
    m=b.nymin.values; ts=b.index.values.astype("datetime64[s]").astype("int64"); ok=inwin(m,s,e)
    up=np.zeros(len(b),bool); dn=np.zeros(len(b),bool)
    up[1:]=(rsi[:-1]<30)&(rsi[1:]>=30); dn[1:]=(rsi[:-1]>70)&(rsi[1:]<=70)
    out=[]; sg=0; N=len(b)
    for i in range(30,N):
        if sg!=0:
            why=None
            if ts[i]>=dead: why="flat"
            elif (sg>0 and dn[i-1]) or (sg<0 and up[i-1]): why="cross"
            if why: out.append((ets,d,d*((o[i]-d*ho[i])/ep-1),why,ts[i]-dead if why=="flat" else 0)); sg=0
        if sg==0 and ok[i] and ts[i]-ts[i-1]==900:
            s0=1 if up[i-1] else (-1 if dn[i-1] else 0)
            if s0:
                sg=s0; d=-s0 if flip else s0; ep=o[i]+d*ho[i]; ets=ts[i]; st=ep-d*stopk*atr[i-1]
                dm=(flat-m[i])%1440; dm=1440 if dm==0 else dm; dead=ts[i]+dm*60
        if sg!=0 and stopk:
            if d>0 and bl[i]<=st: out.append((ets,d,st/ep-1,"stop",0)); sg=0
            elif d<0 and ah[i]>=st: out.append((ets,d,-(st/ep-1),"stop",0)); sg=0
    r=pd.DataFrame(out,columns=["ts","dir","ret","why","late"]); r["t"]=pd.to_datetime(r.ts,unit="s",utc=True).dt.tz_convert("America/New_York"); r["year"]=r.t.dt.year
    return r
def per(y): return np.where(y<=2022,"P1",np.where(y<=2024,"P2","P3"))
def summ(r,label):
    if len(r)==0: print(label,"none"); return
    r=r.assign(P=per(r.year)); g=r.groupby("P").ret
    s=" ".join(f"{k}: n={int(g.count()[k])} sum={g.sum()[k]*100:+.1f}% mean={g.mean()[k]*1e4:+.2f}bp" for k in g.count().index)
    t=r.ret.mean()/r.ret.std()*np.sqrt(len(r))
    print(f"{label:28s} n={len(r)} sum={r.ret.sum()*100:+.1f}% mean={r.ret.mean()*1e4:+.2f}bp t={t:+.2f} | {s}",flush=True)
