import numpy as np, pandas as pd, sys
from sim import run, WS, PAPER, SCRIPT, summ, dd, line
pd.set_option('display.width',250); rng=np.random.default_rng(488)
P=print
def losing_run(r):
    best=(0,0.0); c=0; s=0.0
    for x in r:
        if x<0: c+=1; s+=x
        else: c=0; s=0.0
        if s<best[1]: best=(c,s)
    return best
def boot(ta,tb,nb=4000,scale=1.0):
    """month-block bootstrap of (a - scale*b): total, and total/|worst fall|"""
    ms=pd.period_range('2021-01','2026-11',freq='M')
    ga={m:g.ret.values for m,g in ta.groupby(ta.index.tz_localize(None).to_period('M'))}; gb={m:g.ret.values*scale for m,g in tb.groupby(tb.index.tz_localize(None).to_period('M'))}
    e=np.array([]); dt=[];dr=[]
    for _ in range(nb):
        pick=rng.integers(0,len(ms),len(ms))
        a=np.concatenate([ga.get(ms[i],e) for i in pick]); b=np.concatenate([gb.get(ms[i],e) for i in pick])
        dt.append(a.sum()-b.sum()); dr.append(a.sum()/max(-dd(a),1e-9)-b.sum()/max(-dd(b),1e-9))
    dt=np.array(dt);dr=np.array(dr)
    return f"total diff mean {dt.mean():+.1f} [5%,95%] [{np.percentile(dt,5):+.1f},{np.percentile(dt,95):+.1f}] P(>0)={np.mean(dt>0):.0%} | total/worst-fall diff median {np.median(dr):+.2f} [{np.percentile(dr,5):+.2f},{np.percentile(dr,95):+.2f}] P(>0)={np.mean(dr>0):.0%}"
def cl_boot(t,mask,nb=4000):
    """month-cluster bootstrap of mean(ret|mask)-mean(ret|~mask)"""
    per=t.index.tz_localize(None).to_period('M'); codes,u=pd.factorize(per); r=t.ret.values; m=np.asarray(mask)
    idx=[np.where(codes==i)[0] for i in range(len(u))]; out=[]
    for _ in range(nb):
        ii=np.concatenate([idx[i] for i in rng.integers(0,len(u),len(u))])
        a=r[ii][m[ii]]; b=r[ii][~m[ii]]
        if len(a) and len(b): out.append(a.mean()-b.mean())
    out=np.array(out); return f"diff {r[m].mean()-r[~m].mean():+.3f} [5%,95%] [{np.percentile(out,5):+.3f},{np.percentile(out,95):+.3f}] P(>0)={np.mean(out>0):.0%}"

for name,o in (('A. PAPER-BOOK RULES AS DESCRIBED (daily close for flush test, unfilled ladder blocks, CPI = bar before only)',PAPER),('B. SCRIPT-ALIGNED (what dk_v2_review.py computes)',SCRIPT)):
    P('='*150); P(name); R={k:run(v,**o) for k,v in WS.items()}; base=R['10/20/30/40']
    P('\n[1] headline'); [P('  '+line(k,t)) for k,t in R.items()]
    P('\n[2] is it edge or just more money at work?')
    P(f"  {'weights':12s} {'avgfill':>7s} {'ret/unit filled':>15s} {'tot/worstfall':>13s} {'worst camp':>10s} {'worst yr':>9s} {'last12m':>8s} | by year 2021..2026")
    for k,t in R.items():
        s=summ(t); y=t.ret.groupby(t.index.year).sum(); l12=t.ret[t.index>=pd.Timestamp('2025-12-01',tz='UTC')].sum()
        P(f"  {k:12s} {t.fill.mean():7.1%} {t.ret.sum()/t.fill.sum():+15.3f} {s['tot']/-s['dd']:13.2f} {t.ret.min():+10.2f} {y.min():+9.1f} {l12:+8.1f} | "+' '.join(f"{v:+6.1f}" for v in y.reindex(range(2021,2027)).fillna(0)))
    P('  size-matched: base scaled up to the same average money filled (k = fill ratio):')
    for k,t in R.items():
        if k=='10/20/30/40': continue
        kk=t.fill.mean()*len(t)/(base.fill.mean()*len(base)); P(f"    {k:12s} k={kk:.2f}: total {t.ret.sum():+.1f} v scaled base {kk*base.ret.sum():+.1f}; worst fall {dd(t.ret):+.1f} v scaled base {kk*dd(base.ret):+.1f}")
    P('  month-block bootstrap, alternative minus base (4000 draws):')
    for k,t in R.items():
        if k!='10/20/30/40': P(f"    {k:12s} {boot(t,base)}")
    t=R['20/30/30/20']; kk=t.fill.sum()/base.fill.sum(); P(f"    20/30/30/20 minus SIZE-MATCHED base (x{kk:.2f}): {boot(t,base,scale=kk)}")
    P('\n[3] stop fragility: 4-rung campaigns and losing runs')
    for k,t in R.items():
        f=t.ret[t.n==4]; st=t.ret[(t.why=='stop')]; lr=losing_run(t.ret.values)
        P(f"  {k:12s} 4-rung n={len(f)} mean={f.mean():+.2f} median={f.median():+.2f} p10={f.quantile(.1):+.2f} worst={f.min():+.2f} win={np.mean(f>0):.0%} sum={f.sum():+.1f} | stopped n={len(st)} mean={st.mean():+.2f} worst={st.min():+.2f} sum={st.sum():+.1f} | worst losing run: {lr[0]} in a row, {lr[1]:+.1f} | losers n={np.sum(t.ret<0)} win%={np.mean(t.ret>0):.0%}")
    P('  stop distance (steps below rung 4): total / worst fall / total:worstfall')
    for sk in (0.5,1.0,1.5,2.0):
        P(f"   stop {sk}: "+' | '.join(f"{k} {x.ret.sum():+.1f}/{dd(x.ret):+.1f}/{x.ret.sum()/-dd(x.ret):.1f}" for k,x in ((k,run(v,stop_k=sk,**o)) for k,v in WS.items())))
    P('\n[4] look-ahead and execution checks (mean per campaign / total / worst fall)')
    tests=(('as is',{}),('1-bar delay on every fill and exit (next open)',dict(exec_delay=True)),('no target on a bar with a new fill',dict(no_tp_on_fill_bar=True)),
           ('bid must be traded through by 0.05%',dict(through=0.0005)),('CPI: flat window as live book (-30m..+2h)',dict(cpi_mode='window')),('CPI: script quirk (anything held/filled after release is dumped)',dict(cpi_mode='sticky')),
           ('PEEK daily context uses the incomplete day (deliberate)',dict(ctx_peek=True)),('PEEK level includes current bar (deliberate)',dict(level_peek=True)))
    for nm,x in tests:
        oo=dict(o); oo.update(x); rr={k:run(v,**oo) for k,v in WS.items()}
        rank=' > '.join(sorted(rr,key=lambda k:-rr[k].ret.sum()/-dd(rr[k].ret)))
        P(f"  {nm:62s} "+' | '.join(f"{rr[k].ret.mean():+.3f}/{rr[k].ret.sum():+.0f}/{dd(rr[k].ret):+.1f}" for k in rr)+f"   rank by total/worstfall: {rank}")
    P('  bids placed late (base weights; 20/30/30/20):')
    for hrs in (0,1,2,4):
        a=run(WS['10/20/30/40'],late=4*hrs,**o); b=run(WS['20/30/30/20'],late=4*hrs,**o); P(f"   {hrs}h late: base n={len(a)} mean={a.ret.mean():+.3f} total={a.ret.sum():+.1f} fall={dd(a.ret):+.1f} | 20/30/30/20 mean={b.ret.mean():+.3f} total={b.ret.sum():+.1f} fall={dd(b.ret):+.1f}")
    P('\n[5] sessions (base weights), month-clustered bootstrap')
    for k in ('10/20/30/40','20/30/30/20'):
        t=R[k]; P(f"  {k}:")
        for hh,g in t.groupby('hour'): h=len(g)//2; P(f"    set {hh:02d}:00 n={len(g)} mean={g.ret.mean():+.3f} halves={g.ret[:h].mean():+.3f}/{g.ret[h:].mean():+.3f} total={g.ret.sum():+.1f} per unit filled={g.ret.sum()/g.fill.sum():+.3f} 4-rung={np.mean(g.n==4):.0%}")
        P(f"    13:00 minus 07:00: {cl_boot(t,t.hour.values==13)}")
        ses=pd.cut(t.fh,[-1,7,12,20,23],labels=['Asia','London','NewYork','late'])
        for nm,g in t.groupby(ses,observed=True):
            h=len(g)//2; P(f"    first fill {nm:8s} n={len(g)} mean={g.ret.mean():+.3f} halves={g.ret[:h].mean():+.3f}/{g.ret[h:].mean():+.3f} total={g.ret.sum():+.1f} win={np.mean(g.ret>0):.0%} | v rest: {cl_boot(t,(ses==nm).values)}")
        P('    13:00 v 07:00 by year: '+' '.join(f"{y}:{g.ret[g.hour==13].mean():+.2f}v{g.ret[g.hour==7].mean():+.2f}" for y,g in t.groupby(t.index.year)))
