import pandas as pd, numpy as np, sys
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601")
ny=x.index.tz_convert("America/New_York"); x["d"]=ny.date; x["m"]=ny.hour*60+ny.minute-570; x=x[(x.m>=0)&(x.m<390)]
days=[]; O=[];H=[];L=[];C=[]
for d,g in x.groupby("d"):
    if len(g)<370: continue
    g=g.set_index("m").reindex(range(390)); c=g.close.ffill().bfill(); o=g.open.fillna(c.shift(1)).fillna(c); h=g.high.fillna(np.maximum(o,c)); l=g.low.fillna(np.minimum(o,c))
    days.append(d); O.append(o.values);H.append(h.values);L.append(l.values);C.append(c.values)
O=np.concatenate(O);H=np.concatenate(H);L=np.concatenate(L);C=np.concatenate(C); ND=len(days); N=len(C)
yrs=np.repeat([d.year for d in days],390)
# 15m candles
K=N//15; o15=O.reshape(K,15)[:,0]; c15=C.reshape(K,15)[:,-1]; h15=H.reshape(K,15).max(1); l15=L.reshape(K,15).min(1); r15=h15-l15
med20=pd.Series(r15).rolling(20).median().shift(1).values
# daily trend
dc=C.reshape(ND,390)[:,-1]; e50=pd.Series(dc).ewm(span=50).mean().shift(1).values; e200=pd.Series(dc).ewm(span=200).mean().shift(1).values; up=np.repeat(e50>e200,390)
# hourly bias at each minute: current 60-min block (from 09:30) has swept previous block's high and not its low (so far)
hb=np.zeros(N,int)
for d in range(ND):
    s=d*390
    for b in range(7):
        a0=s+b*60; a1=min(a0+60,s+390)
        if b==0:
            if d==0: continue
            p0=s-30; p1=s
        else: p0=a0-60; p1=a0
        ph=H[p0:p1].max(); pl=L[p0:p1].min(); rh=np.maximum.accumulate(H[a0:a1]); rl=np.minimum.accumulate(L[a0:a1])
        hb[a0:a1]=np.where((rh>ph)&~(rl<pl),-1,np.where((rl<pl)&~(rh>ph),1,0))
def sim(i,side,stop,tgt,maxm=60,be=False):
    """enter at close of minute i; returns (R, bp) or None"""
    e=C[i]; risk=(stop-e)*(-side)
    if risk<=0 or (tgt-e)*side<=0: return None
    end=min(i+maxm,(i//390+1)*390-1); st=stop
    for j in range(i+1,end+1):
        if side>0:
            if L[j]<=st: return ((st-e)/risk,(st-e)/e*1e4)
            if H[j]>=tgt: return ((tgt-e)/risk,(tgt-e)/e*1e4)
            if be and H[j]>=e+risk: st=max(st,e)
        else:
            if H[j]>=st: return ((e-st)/risk,(e-st)/e*1e4)
            if L[j]<=tgt: return ((e-tgt)/risk,(e-tgt)/e*1e4)
            if be and L[j]<=e-risk: st=min(st,e)
    return ((C[end]-e)*side/risk,(C[end]-e)*side/e*1e4)
T=[]   # model, variant, i, side, R, bp
def add(model,i,side,stop,tgt,arng_ok,maxm=60):
    e=C[i]; risk=abs(stop-e)
    for var,kw,tg in (("base",{},tgt),("2R",{},e+2*risk*side),("BE",{"be":True},tgt)):
        r=sim(i,side,stop,tg,maxm,**kw)
        if r: T.append((model,var,i,side,r[0],r[1],arng_ok))
for d in range(ND):
    k0=d*26
    for B in range(k0+1,k0+26):
        A=B-1; hs=h15[B]>h15[A] and c15[B]<h15[A]; ls=l15[B]<l15[A] and c15[B]>l15[A]
        if hs==ls: continue
        side=-1 if hs else 1; ext=h15[B] if hs else l15[B]; tgt=l15[A] if hs else h15[A]; ok=bool(r15[A]>=med20[A]) if med20[A]==med20[A] else False
        ib=B*15+14
        add("M1 sweep",ib,side,ext,tgt,ok)
        if B+1<k0+26:
            Cc=B+1
            if l15[B]<=c15[Cc]<=h15[B] and ((hs and h15[Cc]<=h15[B]) or (ls and l15[Cc]>=l15[B])): add("M2 reversal",Cc*15+14,side,ext,tgt,ok)
        # CISD
        seg=slice(B*15,B*15+15); hm=B*15+(int(np.argmax(H[seg])) if hs else int(np.argmin(L[seg])))
        j=hm
        while j-1>=B*15-15 and ((C[j-1]>O[j-1]) if hs else (C[j-1]<O[j-1])) and ((C[j]>O[j]) if hs else (C[j]<O[j])): j-=1
        lvl=O[j]
        t=None
        for u in range(hm+1,min(ib+16,(d+1)*390)):
            if (hs and H[u]>ext) or (ls and L[u]<ext): break
            if (hs and C[u]<lvl) or (ls and C[u]>lvl): t=u; break
        if t is not None:
            if t>=ib: add("M3 sweep+CISD",t,side,ext,tgt,ok); conf=t
            else: add("M3e early CISD",t,side,(H[B*15:t+1].max() if hs else L[B*15:t+1].min()),tgt,ok); conf=ib
            for u in range(max(conf,t)+1,min(max(conf,t)+31,(d+1)*390)):
                if (hs and H[u]>ext) or (ls and L[u]<ext): break
                if (hs and H[u]>lvl and C[u]<lvl) or (ls and L[u]<lvl and C[u]>lvl): add("M4 CISD retest",u,side,ext,tgt,ok); break
    for Cc in range(k0+2,k0+25):
        A=Cc-2; B=Cc-1; body=abs(c15[Cc]-o15[Cc])
        if r15[Cc]<=0 or body<0.6*r15[Cc]: continue
        if c15[Cc]<l15[B] and l15[A]>h15[Cc] and c15[Cc]<o15[Cc]:   # bearish continuation
            edge=h15[Cc]; far=l15[A]; tg=c15[Cc]-r15[Cc]
            for u in range(Cc*15+15,min(Cc*15+45,(d+1)*390)):
                if H[u]>edge:
                    e=edge; risk=far-e
                    if risk>0 and tg<e:
                        # enter at the edge (limit traded through): simulate from u using close-based sim with entry price override
                        r=None; st=far
                        if H[u]>=st: r=(-1.0,-(st-e)/e*1e4)
                        else:
                            end=min(u+60,(d+1)*390-1)
                            for j in range(u+1,end+1):
                                if H[j]>=st: r=(-1.0,-(st-e)/e*1e4); break
                                if L[j]<=tg: r=((e-tg)/risk,(e-tg)/e*1e4); break
                            if r is None: r=((e-C[end])/risk,(e-C[end])/e*1e4)
                        T.append(("M5 continuation","base",u,-1,r[0],r[1],True))
                    break
        if c15[Cc]>h15[B] and h15[A]<l15[Cc] and c15[Cc]>o15[Cc]:
            edge=l15[Cc]; far=h15[A]; tg=c15[Cc]+r15[Cc]
            for u in range(Cc*15+15,min(Cc*15+45,(d+1)*390)):
                if L[u]<edge:
                    e=edge; risk=e-far
                    if risk>0 and tg>e:
                        r=None; st=far
                        if L[u]<=st: r=(-1.0,-(e-st)/e*1e4)
                        else:
                            end=min(u+60,(d+1)*390-1)
                            for j in range(u+1,end+1):
                                if L[j]<=st: r=(-1.0,-(e-st)/e*1e4); break
                                if H[j]>=tg: r=((tg-e)/risk,(tg-e)/e*1e4); break
                            if r is None: r=((C[end]-e)/risk,(C[end]-e)/e*1e4)
                        T.append(("M5 continuation","base",u,1,r[0],r[1],True))
                    break
# M6 order blocks on the continuous 15m series, swing length 5
sw=5; lastlow=None; lasthigh=None; pend=[]
for k in range(2*sw,K):
    s=k-sw
    if l15[s]==l15[s-sw:s+sw+1].min(): lastlow=l15[s]
    if h15[s]==h15[s-sw:s+sw+1].max(): lasthigh=h15[s]
    if lastlow is not None and c15[k]<lastlow:
        j=k-1
        while j>k-10 and not c15[j]>o15[j]: j-=1
        if c15[j]>o15[j]: pend.append((k,-1,l15[j],h15[j]))
        lastlow=None
    if lasthigh is not None and c15[k]>lasthigh:
        j=k-1
        while j>k-10 and not c15[j]<o15[j]: j-=1
        if c15[j]<o15[j]: pend.append((k,1,h15[j],l15[j]))
        lasthigh=None
for k,side,near,far in pend:
    hgt=abs(far-near)
    if hgt<=0: continue
    for u in range(k*15+15,min(k*15+15+390,N)):
        if (side<0 and H[u]>near) or (side>0 and L[u]<near):
            e=near; tg=e+side*hgt; r=None; end=min(u+120,(u//390+1)*390-1)
            if (side<0 and H[u]>=far) or (side>0 and L[u]<=far): r=(-1.0,-hgt/e*1e4)
            else:
                for j in range(u+1,end+1):
                    if (side<0 and H[j]>=far) or (side>0 and L[j]<=far): r=(-1.0,-hgt/e*1e4); break
                    if (side<0 and L[j]<=tg) or (side>0 and H[j]>=tg): r=(1.0,hgt/e*1e4); break
                if r is None: r=((C[end]-e)*side/hgt,(C[end]-e)*side/e*1e4)
            T.append(("M6 order block retest","base",u,side,r[0],r[1],True)); break
D=pd.DataFrame(T,columns=["model","var","i","side","R","bp","arng"]); D["y"]=yrs[D.i.values]; D["m"]=D.i%390; D["hb"]=hb[D.i.values]; D["up"]=up[D.i.values]
D["net"]=D.bp-0.5; D.to_csv("runs/research/aoi_mntdude/trades.csv.gz",index=False)
def st(v):
    if len(v)<20: return f"n {len(v):5d}"
    return f"n {len(v):5d} {v.mean():+6.2f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f} win {(v>0).mean():.0%}"
def line(lab,g): print(f"  {lab:34s} all {st(g.net)} | 2016-20 {st(g.net[g.y<2021])} | 2021-26 {st(g.net[g.y>=2021])} | meanR {g.R.mean():+.3f} | per yr {len(g)/10.9:.0f}")
print(f"days {ND}, trades {len(D)}; net of 0.5bp")
for mdl in D.model.unique():
    print(mdl)
    for var in D[D.model==mdl]["var"].unique():
        g=D[(D.model==mdl)&(D["var"]==var)]
        line(f"{var} all hours",g)
        if var=="base":
            line("  NY AM 09:30-11:00",g[g.m<90]); line("  NY PM 13:30-16:00",g[g.m>=240]); line("  midday",g[(g.m>=90)&(g.m<240)])
            line("  longs",g[g.side>0]); line("  shorts",g[g.side<0])
            line("  gated: hourly bias agrees",g[g.hb==g.side]); line("  gated: daily trend agrees",g[((g.side>0)&g.up)|((g.side<0)&~g.up)]); line("  gated: both",g[(g.hb==g.side)&(((g.side>0)&g.up)|((g.side<0)&~g.up))])
            line("  swept candle >= median range",g[g.arng])
