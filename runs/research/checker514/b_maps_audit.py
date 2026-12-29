import sys; sys.path.insert(0,"/home/claude/qlab/runs/research/checker514"); from lib import *
P=load_all(list(BUILD)); o=[]
def pr(*a):
    s=" ".join(str(x) for x in a); print(s,flush=True); o.append(s)
@njit(cache=True)
def outcome(H,L,k,px,w,mid,sd,hor):
    """win: +0.3w before -0.3w (adverse checked first); full: +1w before back at old middle. returns win(1/0/-1), full(1/0/-1)"""
    win=-1; full=-1; N=len(H)
    for q in range(k+1,min(k+1+hor,N)):
        if sd==1: fav=(H[q]-px)/w; adv=(L[q]-px)/w; atmid=L[q]<=mid
        else: fav=(px-L[q])/w; adv=(px-H[q])/w; atmid=H[q]>=mid
        if win<0:
            if adv<=-0.3: win=0
            elif fav>=0.3: win=1
        if full<0:
            if atmid: full=0
            elif fav>=1.0: full=1
        if win>=0 and full>=0: break
    return win,full
# ---- claim 1: 4h map
rows=[]
for n,p in P.items():
    H,L,C=p["H4"],p["L4"],p["C4"]; N=len(C)
    for r in p["cl"]:
        j=r["end"]; sd=r["exit"]; w=r["RH"]-r["RL"]
        if j+97>=N: continue
        win,full=outcome(H,L,j,C[j],w,(r["RH"]+r["RL"])/2,sd,240)
        rows.append(dict(mkt=n,grp=p["grp"],t=p["t4"][j],sd=sd,win=win,full=full,ext=sd*(C[j]-(r["RH"] if sd==1 else r["RL"]))/w,up=bool(p["up4"][j])))
T=pd.DataFrame(rows); T.to_pickle(f"{HERE}/cache/map1.pkl")
def wr(g): g=g[g.win>=0]; n=len(g); p=g.win.mean(); return f"{len(g)} events, WIN {p:.1%} (+/-{1.96*np.sqrt(p*(1-p)/n):.1%})"
pr("CLAIM 1 (4h map, own code)"); pr(" up-breaks all:",wr(T[T.sd==1]),"| mean ext",round(T[T.sd==1].ext.mean(),3)); pr(" lost lows all:",wr(T[T.sd==-1]))
for g in ("crypto","index","metals/oil"): pr(f"  {g}: up {wr(T[(T.sd==1)&(T.grp==g)])} ; lost lows {wr(T[(T.sd==-1)&(T.grp==g)])}")
for lab,m in (("2020-23",T.t<"2024"),("2024-26",T.t>="2024")): pr(f"  up-breaks {lab}: {wr(T[(T.sd==1)&m])}")
x=T[(T.sd==1)&(T.win>=0)]; pm=x.groupby("mkt").win.mean(); pr(f"  up-breaks by market: min {pm.min():.0%} max {pm.max():.0%}; markets above 50%: {(pm>0.5).sum()}/18")
# baseline: same +0.3/-0.3 test from a random 4h close in the same market (same w/price ratio) = drift benchmark
rng=np.random.default_rng(1); base=[]
x=T[T.sd==1]
for _ in range(200):
    ws=[]
    for n,g in x.groupby("mkt"):
        p=P[n]; N=len(p["C4"]); js=rng.integers(100,N-250,len(g)); wf=rng.permutation(np.array([ (r["RH"]-r["RL"])/p["C4"][r["end"]] for r in p["cl"] if r["exit"]==1 and r["end"]+97<N]))[:len(g)]
        for j,f in zip(js,wf):
            w_,_=outcome(p["H4"],p["L4"],j,p["C4"][j],f*p["C4"][j],0.0,1,240)
            if w_>=0: ws.append(w_)
    base.append(np.mean(ws))
base=np.array(base); real=x[x.win>=0].win.mean(); pr(f"  drift benchmark: random 4h close, same market, same range-height: WIN {base.mean():.1%} (5-95%: {np.percentile(base,5):.1%}-{np.percentile(base,95):.1%}); real up-break {real:.1%} beats {(base<real).mean():.0%} of 200")
# ---- claim 2: confirmation speed on 15m
rows=[]
for n,p in P.items():
    t=p["t"]; H,L,C=p["H"],p["L"],p["C"]; N=len(C); mn=t.minute.values; hr=t.hour.values; e1=mn==45; e4=e1&(hr%4==3)
    for r in p["cl"]:
        RH,RL=r["RH"],r["RL"]; w=RH-RL; mid=(RH+RL)/2
        a=int(np.searchsorted(t.asi8,(p["t4"][r["det"]]+pd.Timedelta(hours=4)).value)); b=int(p["last15"][r["end"]]); last={}
        for k in range(max(a,20),b+1):
            for sd,edge in ((1,RH),(-1,RL)):
                ok=lambda i:(C[i]>edge) if sd==1 else (C[i]<edge)
                ev=[]
                if ok(k):
                    if not ok(k-1): ev.append("C15")
                    if e1[k] and not ok(k-4): ev.append("C1H")
                    if e4[k] and not ok(k-16): ev.append("C4H")
                if k==b and sd==r["exit"]: ev.append("SCAN")
                for kind in ev:
                    if k-last.get((kind,sd),-999)<192 or k+800>=N: continue
                    last[(kind,sd)]=k; win,full=outcome(H,L,k,C[k],w,mid,sd,1536)
                    rows.append(dict(mkt=n,grp=p["grp"],t=t[k],kind=kind,sd=sd,ext=sd*(C[k]-edge)/w,win=win,full=full))
U=pd.DataFrame(rows); U.to_pickle(f"{HERE}/cache/map2.pkl")
pr("\nCLAIM 2 (confirmation speed, own code; 15m data; one event of each kind per side per two days while the range lives)")
for sd,lab in ((1,"UP-BREAKS"),(-1,"LOST LOWS")):
    pr(" "+lab)
    for kind in ("C15","C1H","C4H","SCAN"):
        g=U[(U.sd==sd)&(U.kind==kind)]; gw=g[g.win>=0]; a=gw[gw.t<"2024"].win.mean(); b=gw[gw.t>="2024"].win.mean()
        pr(f"   {kind:4s} {len(g):5d} | entry {g.ext.mean():+.3f} beyond | WIN {gw.win.mean():.1%} (+/-{1.96*np.sqrt(.25/len(gw)):.1%}) | FULL {(g.full==1).mean():.0%} FALSE {(g.full==0).mean():.0%} | 2020-23 {a:.0%} 2024-26 {b:.0%}")
for g_ in ("crypto","index","metals/oil"):
    pr(f"  up-breaks {g_}: "+" ; ".join(f"{k} WIN {U[(U.sd==1)&(U.kind==k)&(U.grp==g_)&(U.win>=0)].win.mean():.0%}" for k in ("C15","C1H","C4H","SCAN")))
# ---- look-ahead audit of walk: truncation test
pr("\nAUDIT: truncation test of structure_scanner.walk (ranges found using only data to bar n must equal the full-run ranges)")
bad=0; tot=0
for n in ("BTCUSDT","SOLUSDT","USATECHIDXUSD","XAUUSD","LIGHTCMDUSD","GBRIDXGBP"):
    p=P[n]; d4=p["d4"]; full=p["cl"]; N=len(d4); rng=np.random.default_rng(5)
    for cut in rng.integers(500,N-10,12):
        cl,cur,_=S.walk(d4.iloc[:cut]); ref=[r for r in full if r["end"]<cut]; tot+=1
        same=len(cl)==len(ref) and all(a["det"]==b["det"] and a["end"]==b["end"] and a["RH"]==b["RH"] and a["RL"]==b["RL"] and a["exit"]==b["exit"] for a,b in zip(cl,ref))
        live=[r for r in full+([p["cur"]] if p["cur"] else []) if r["det"]<cut and r.get("end",10**9)>=cut]
        same2=(cur is None and not live) or (cur is not None and len(live)==1 and cur["det"]==live[0]["det"] and cur["RH"]==live[0]["RH"] and cur["RL"]==live[0]["RL"])
        if not (same and same2): bad+=1
pr(f"  {tot} truncations on 6 markets: {bad} mismatches")
# how late is detection? bars from last swing used to detection; share of time in a range
ages=[]; live=0; tb=0
for n,p in P.items():
    for r in p["cl"]: ages.append(r["end"]-r["det"]); live+=r["end"]-r["det"]
    tb+=len(p["C4"])
pr(f"  ranges {len(ages)}; median life after detection {np.median(ages):.0f} 4h bars; share of ranges that end within 3 bars of detection {np.mean(np.array(ages)<=3):.1%}; share of all time inside a detected live range {live/tb:.0%}")
open(f"{HERE}/out_b_maps_audit.txt","w").write("\n".join(o))
