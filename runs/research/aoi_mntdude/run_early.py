import sys, io, contextlib, numpy as np, pandas as pd
sys.argv=["x"]; src=open("runs/research/aoi_mntdude/run.py").read().split("T=[]   # model")[0]
exec(src)
T=[]
for d in range(ND):
    k0=d*26
    for B in range(k0+1,k0+26):
        A=B-1; ah=h15[A]; al=l15[A]; rh=-1e18; rl=1e18; lvH=lvL=None; done=False
        for u in range(B*15,min(B*15+30,(d+1)*390)):
            inB=u<B*15+15
            if inB and H[u]>ah and H[u]>rh:
                rh=H[u]; j=u
                while j-1>=B*15-15 and C[j-1]>O[j-1] and C[j]>O[j]: j-=1
                lvH=O[j]; continue_h=True
            elif H[u]>rh and lvH is not None: lvH=None           # newer high after B: setup void
            if inB and L[u]<al and L[u]<rl:
                rl=L[u]; j=u
                while j-1>=B*15-15 and C[j-1]<O[j-1] and C[j]<O[j]: j-=1
                lvL=O[j]
            elif L[u]<rl and lvL is not None: lvL=None
            if lvH is not None and H[u]<rh and C[u]<lvH and not (inB and H[u]==rh):
                e=C[u]; ok=bool(r15[A]>=med20[A]) if med20[A]==med20[A] else False
                for var,kw,tg in (("base",{},al),("2R",{},e-2*(rh-e)),("BE",{"be":True},al)):
                    r=sim(u,-1,rh,tg,60,**kw)
                    if r: T.append(("M3h early CISD honest",var,u,-1,r[0],r[1],ok))
                done=True
            elif lvL is not None and L[u]>rl and C[u]>lvL:
                e=C[u]; ok=bool(r15[A]>=med20[A]) if med20[A]==med20[A] else False
                for var,kw,tg in (("base",{},ah),("2R",{},e+2*(e-rl)),("BE",{"be":True},ah)):
                    r=sim(u,1,rl,tg,60,**kw)
                    if r: T.append(("M3h early CISD honest",var,u,1,r[0],r[1],ok))
                done=True
            if done: break
D=pd.DataFrame(T,columns=["model","var","i","side","R","bp","arng"]); D["y"]=yrs[D.i.values]; D["m"]=D.i%390; D["hb"]=hb[D.i.values]; D["up"]=up[D.i.values]; D["net"]=D.bp-0.5
def st(v):
    if len(v)<20: return f"n {len(v):5d}"
    return f"n {len(v):5d} {v.mean():+6.2f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f} win {(v>0).mean():.0%}"
def line(lab,g): print(f"  {lab:34s} all {st(g.net)} | 2016-20 {st(g.net[g.y<2021])} | 2021-26 {st(g.net[g.y>=2021])} | meanR {g.R.mean():+.3f} | per yr {len(g)/10.9:.0f}")
for var in ("base","2R","BE"):
    g=D[D["var"]==var]; line(f"{var} all hours",g)
    if var=="base":
        line("  NY AM 09:30-11:00",g[g.m<90]); line("  NY PM 13:30-16:00",g[g.m>=240]); line("  midday",g[(g.m>=90)&(g.m<240)]); line("  longs",g[g.side>0]); line("  shorts",g[g.side<0])
        line("  gated: hourly bias agrees",g[g.hb==g.side]); line("  gated: daily trend agrees",g[((g.side>0)&g.up)|((g.side<0)&~g.up)]); line("  gated: both",g[(g.hb==g.side)&(((g.side>0)&g.up)|((g.side<0)&~g.up))]); line("  swept candle >= median range",g[g.arng])
        line("  gross (no cost)",g.assign(net=g.bp))
