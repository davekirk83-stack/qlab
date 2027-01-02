import pandas as pd, numpy as np, glob, sys
def run(df, g, label, costfn, sess=None, seg=None, hid=None):
    """df: base bars (UTC index, open high low close). g: base bars per higher candle. hid: candle id per bar (else index//g). seg: segment id."""
    O,H,L,C=(df[c].values.astype(float) for c in ("open","high","low","close")); N=len(C)
    if hid is None: hid=np.arange(N)//g
    if seg is None: seg=np.zeros(N,int)
    # candle ranges (complete only)
    ch=np.flatnonzero(np.diff(hid)!=0)+1; st=np.r_[0,ch]; en=np.r_[ch,N]-1
    ok=(en-st+1)==g; K=len(st)
    h=np.array([H[a:b+1].max() for a,b in zip(st,en)]); l=np.array([L[a:b+1].min() for a,b in zip(st,en)]); o=O[st]; c=C[en]; r=h-l
    ema=pd.Series(c).ewm(span=50).mean().shift(1).values
    segend={}
    se=np.flatnonzero(np.diff(seg)!=0); ends=np.r_[se,N-1]; segend=np.zeros(N,int); a=0
    for e in ends: segend[a:e+1]=e; a=e+1
    T=[]
    def sim(i,side,stop,tgt,e=None):
        e=C[i] if e is None else e; risk=(stop-e)*(-side)
        if risk<=0 or (tgt-e)*side<=0: return None
        end=min(i+4*g,segend[i])
        for j in range(i+1,end+1):
            if side>0:
                if L[j]<=stop: return (stop-e)/e*1e4
                if H[j]>=tgt: return (tgt-e)/e*1e4
            else:
                if H[j]>=stop: return (e-stop)/e*1e4
                if L[j]<=tgt: return (e-tgt)/e*1e4
        return (C[end]-e)*side/e*1e4
    for B in range(1,K):
        A=B-1
        if not (ok[A] and ok[B]) or seg[st[A]]!=seg[en[B]]: continue
        tr=0 if ema[B]!=ema[B] else (1 if c[A]>ema[B] else -1)
        hs=h[B]>h[A] and c[B]<h[A]; ls=l[B]<l[A] and c[B]>l[A]
        if hs!=ls:
            side=-1 if hs else 1; ext=h[B] if hs else l[B]; tgt=l[A] if hs else h[A]
            x=sim(en[B],side,ext,tgt)
            if x is not None: T.append(("M1 sweep",en[B],side,x,tr))
            if B+1<K and ok[B+1] and seg[en[B+1]]==seg[st[A]]:
                Cc=B+1
                if l[B]<=c[Cc]<=h[B] and ((hs and h[Cc]<=h[B]) or (ls and l[Cc]>=l[B])):
                    x=sim(en[Cc],side,ext,tgt)
                    if x is not None: T.append(("M2 reversal",en[Cc],side,x,tr))
        # honest early CISD
        rh=-1e18; rl=1e18; lvH=lvL=None
        for u in range(st[B],min(en[B]+g+1,segend[st[B]]+1)):
            inB=u<=en[B]; newh=False; newl=False
            if inB and H[u]>h[A] and H[u]>rh:
                rh=H[u]; j=u
                while j-1>=st[A] and C[j-1]>O[j-1] and C[j]>O[j]: j-=1
                lvH=O[j]; newh=True
            elif H[u]>rh and lvH is not None: lvH=None
            if inB and L[u]<l[A] and L[u]<rl:
                rl=L[u]; j=u
                while j-1>=st[A] and C[j-1]<O[j-1] and C[j]<O[j]: j-=1
                lvL=O[j]; newl=True
            elif L[u]<rl and lvL is not None: lvL=None
            if lvH is not None and not newh and C[u]<lvH:
                x=sim(u,-1,rh,l[A])
                if x is not None: T.append(("M3h early CISD",u,-1,x,tr))
                break
            if lvL is not None and not newl and C[u]>lvL:
                x=sim(u,1,rl,h[A])
                if x is not None: T.append(("M3h early CISD",u,1,x,tr))
                break
        # continuation: B is the strong candle (uses A-1, A, B)
        if A>=1 and ok[A-1] and r[B]>0 and abs(c[B]-o[B])>=0.6*r[B] and en[B]+1<N:
            A0=A-1
            for side in (1,-1):
                if side<0 and c[B]<l[A] and l[A0]>h[B] and c[B]<o[B]: edge=h[B]; far=l[A0]; tg=c[B]-r[B]
                elif side>0 and c[B]>h[A] and h[A0]<l[B] and c[B]>o[B]: edge=l[B]; far=h[A0]; tg=c[B]+r[B]
                else: continue
                for u in range(en[B]+1,min(en[B]+2*g+1,segend[en[B]]+1)):
                    if (side<0 and H[u]>edge) or (side>0 and L[u]<edge):
                        if (side<0 and H[u]>=far) or (side>0 and L[u]<=far): x=-abs(far-edge)/edge*1e4
                        else: x=sim(u,side,far,tg,e=edge)
                        if x is not None: T.append(("M5 continuation",u,side,x,tr))
                        break
    D=pd.DataFrame(T,columns=["model","i","side","bp","tr"])
    if not len(D): print(label,"no trades"); return D
    ts=df.index[D.i.values]; D["t"]=ts; D["net"]=D.bp-costfn(ts,C[D.i.values]); mid=df.index[N//2]; D["h2"]=ts>=mid
    yrs=(df.index[-1]-df.index[0]).days/365.25
    def s(v): return f"n {len(v):5d} {v.mean():+6.2f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f}" if len(v)>=20 and v.std()>0 else f"n {len(v):5d}"
    print(f"\n{label} ({df.index[0].date()} to {df.index[-1].date()}, halves split {mid.date()})")
    for m,gm in D.groupby("model"):
        print(f"  {m:18s} all {s(gm.net)} | 1st half {s(gm.net[~gm.h2])} | 2nd half {s(gm.net[gm.h2])} | gross {gm.bp.mean():+.2f} | with trend {s(gm.net[gm.tr==gm.side])} (h1 {gm.net[(gm.tr==gm.side)&~gm.h2].mean():+.2f} h2 {gm.net[(gm.tr==gm.side)&gm.h2].mean():+.2f}) | per yr {len(gm)/yrs:.0f}")
        if sess is not None:
            sv=sess(gm.t)
            for nm in pd.unique(sv):
                q=gm[sv==nm]
                if nm!="other": print(f"      {nm:8s} {s(q.net)} | 1st {s(q.net[~q.h2])} | 2nd {s(q.net[q.h2])} | with trend {s(q.net[q.tr==q.side])}")
    return D
def rs(df,rule): return df.resample(rule,label="left",closed="left").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna()
def nysess(t):
    ny=pd.DatetimeIndex(t).tz_convert("America/New_York"); m=ny.hour*60+ny.minute
    return np.where(m>=1200,"Asia",np.where((m>=120)&(m<300),"London",np.where((m>=570)&(m<660),"NY AM",np.where((m>=810)&(m<960),"NY PM","other"))))
if __name__=="__main__":
    which=sys.argv[1]
    if which=="qqq":
        x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601"); ny=x.index.tz_convert("America/New_York"); m=ny.hour*60+ny.minute-570; x=x[(m>=0)&(m<390)]
        for rule,g,lab in (("5min",13,"QQQ 5m bars, 65-minute candles"),("15min",13,"QQQ 15m bars, 195-minute candles")):
            d=rs(x,rule); ny=d.index.tz_convert("America/New_York"); day=pd.factorize(ny.date)[0]; mm=(ny.hour*60+ny.minute-570)//int(rule[:-3]); hid=day*100+mm//g
            run(d,g,lab,lambda t,p:0.5,sess=nysess,seg=day,hid=hid)
    if which=="nq":
        fs=sorted(glob.glob("data_nq_cache/nq_5m_20*.csv.gz")); x=pd.concat([pd.read_csv(f,index_col=0) for f in fs]); x.index=pd.to_datetime(x.index,utc=True); x=x[~x.index.duplicated()].sort_index()
        def cost(t,p):
            ny=pd.DatetimeIndex(t).tz_convert("America/New_York"); m=ny.hour*60+ny.minute; return np.where((m>=570)&(m<960),1.0,2.0)/p*1e4
        for rule,g,hf,lab in (("5min",12,"1h","NQ futures 5m bars, 1-hour candles"),("15min",16,"4h","NQ futures 15m bars, 4-hour candles")):
            d=rs(x,rule); gap=np.r_[0,(np.diff(d.index.values).astype("timedelta64[m]").astype(int)>60).cumsum()]; hid=pd.factorize(d.index.floor(hf))[0]
            run(d,g,lab,cost,sess=nysess,seg=gap,hid=hid)
    if which=="btc":
        x=pd.read_csv("data_binance/BTCUSDT_5m.csv.gz"); x.columns=[c.lower() for c in x.columns]; tc=x.columns[0]
        x.index=pd.to_datetime(x[tc],unit="ms",utc=True) if np.issubdtype(x[tc].dtype,np.number) else pd.to_datetime(x[tc],utc=True,errors="coerce")
        x=x.rename(columns={"o":"open","h":"high","l":"low","c":"close"})[["open","high","low","close"]].sort_index()
        for rule,g,hf,lab in (("5min",12,"1h","BTC 5m bars, 1-hour candles"),("15min",16,"4h","BTC 15m bars, 4-hour candles"),("1h",24,"1D","BTC 1h bars, daily candles")):
            d=rs(x,rule); hid=pd.factorize(d.index.floor(hf))[0]
            for cst in (4.0,10.0): run(d,g,f"{lab}, cost {cst:.0f}bp",lambda t,p,c=cst:c,hid=hid)
