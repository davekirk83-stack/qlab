"""Doc 480. FOMC-cycle weeks (Cieslak, Morse, Vissing-Jorgensen 2019, published on 1994-2016). 
REGISTERED BEFORE RUN. Idea: stocks earn their excess return in EVEN weeks of FOMC cycle time (weeks 0,2,4,6 since the last scheduled meeting; week 0 starts on the meeting day).
Day return t = close(t)/close(t-1); cycle week of day t = floor((t - last scheduled meeting date <= t).days / 7). Known before the day: no look-ahead.
Meetings: src/fomc.py list with 2020-03-15 corrected to 2020-03-18 (unscheduled emergency cut dropped, per doc 418). Sample 2018-01-01..2026-09-30 (list ends Sep 2026): ALL unseen vs the paper.
Primary: long the index in even weeks, flat in odd. Cost: 1bp per switch (entry+exit), financing 1.9bp per held night (calendar nights; weekend = 3) as docs 300/364.
Markets: NDX (primary), SPX, RUT, DAX, FTSE (other markets = confirmation). Halves: 2018-2022 / 2023-26Sep.
PASS MARKS: M1 money: even-week sleeve net a year > 0 on NDX in both halves. M2 specific: even-week mean daily return minus odd-week mean > 0 in both halves on NDX, and on >=3 of 5 markets overall.
M3: placebo = every other offset of the cycle (shift week parity by 1: odd weeks) is the mirror; also 100 random calendars of same block lengths -> real percentile >= 90 on NDX.
Report 1: did it make money (net %/yr, worst drawdown). Report 2: proven? (t of even-minus-odd daily diff, clustered by cycle).
"""
import numpy as np, pandas as pd, sys
sys.path.insert(0,"src"); import fomc
M=[d for d in pd.DatetimeIndex(fomc.FOMC) if d!=pd.Timestamp("2020-03-15")]+[pd.Timestamp("2020-03-18")]
M=pd.DatetimeIndex(sorted(M))
def load(n):
    d=pd.read_csv(f"data_daily/{n}.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize(); return d.close[~d.index.duplicated()]
def run(n,lo="2018-01-01",hi="2026-09-30"):
    c=load(n); r=c.pct_change().loc[lo:hi].dropna()
    idx=r.index; last=M.searchsorted(idx,side="right")-1; ok=last>=0
    days=(idx-M[np.clip(last,0,None)]).days; wk=np.where(ok,days//7,-1)
    nights=np.r_[idx[1:]-idx[:-1],pd.Timedelta(days=1)]; nights=pd.Series(nights).dt.days.shift(1).fillna(1).values  # nights held to earn day t's return = gap since prior day
    return r,wk,nights,idx
def sleeve(r,hold,nights):
    fin=hold*nights*0.00019; sw=np.abs(np.diff(np.r_[0,hold.astype(int)]))*0.0001
    return r.values*hold-fin-sw
def stats(x,idx):
    s=pd.Series(x,index=idx); yrs=len(s)/252; eq=(1+s).cumprod(); dd=(eq/eq.cummax()-1).min()
    return f"{(eq.iloc[-1]**(1/yrs)-1)*100:+6.2f}%/yr dd {dd*100:6.1f}%"
res={}
for n in ["NDX","SPX","RUT","DAX","FTSE"]:
    r,wk,nt,idx=run(n); even=((wk%2==0)&(wk<=6)&(wk>=0)).astype(float)  # weeks 0,2,4,6
    odd=((wk%2==1)&(wk>=0)).astype(float)
    print(f"\n== {n}  days {len(r)}  buy&hold {stats(r.values-nt*0.00019,idx)}  (funded long every night)")
    for lab,h in [("EVEN long",even),("ODD long (mirror)",odd)]:
        x=sleeve(r,h,nt); print(f"  {lab:18s} held {h.mean()*100:4.0f}% days  net {stats(x,idx)}")
    for lab,sel in [("2018-22",idx<"2023-01-01"),("2023-26",idx>="2023-01-01")]:
        e=r.values[(even==1)&sel]; o=r.values[(even==0)&sel&(wk>=0)]
        x=sleeve(r,even,nt)[sel]; print(f"  {lab}: even mean {e.mean()*1e4:+5.1f}bp/day (n{len(e)}) odd {o.mean()*1e4:+5.1f}  diff {(e.mean()-o.mean())*1e4:+5.1f} | even-sleeve net {stats(x,idx[sel])}")
    # clustered t of difference: per-cycle mean even minus odd
    cyc=np.searchsorted(M,idx,side="right")-1; df=pd.DataFrame({"r":r.values,"e":even,"c":cyc})
    g=df[df.c>=0].groupby(["c","e"]).r.mean().unstack().dropna(); d=(g[1.0]-g[0.0]); print(f"  per-cycle even-minus-odd mean {d.mean()*1e4:+.1f}bp/day, cycles {len(d)}, t {d.mean()/d.std()*np.sqrt(len(d)):.2f}")
    # random calendars: shift the whole parity pattern by random block starts
    rng=np.random.default_rng(1); real=r.values[even==1].mean()-r.values[(even==0)&(wk>=0)].mean(); cnt=0; K=300
    for _ in range(K):
        # random week-parity per cycle block structure: random offset 0..13 days added to days-since-meeting
        off=rng.integers(1,13); w2=((days_:=(idx-M[np.clip(np.searchsorted(M,idx,side='right')-1,0,None)]).days+off)//7); e2=((w2%2==0)&(w2<=6))
        v=r.values[e2].mean()-r.values[~e2].mean(); cnt+= v<real
    print(f"  placebo (cycle shifted 1-12 days) percentile of real diff: {cnt/K*100:.0f}")
    res[n]=real
