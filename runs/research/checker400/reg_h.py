"""Doc 400 - Gulf of Mexico hurricane as a supply-shock signal for energy futures.
REGISTERED BEFORE RUN. Mechanism: ~15-17% of US crude output and a large share of refining/gas-processing sit on the Gulf coast; a hurricane
that reaches hurricane strength inside the Gulf forces shut-ins/evacuations (forced physical action), moving supply before prices fully adjust.
EVENT: first HURDAT2 record of each Atlantic storm with max wind >=64kt, lat 20-31N, lon 98W-81.5W. (Variant M: >=96kt.)
ENTRY: close of first trading day strictly AFTER the event calendar date (no look-ahead). EXIT: close N=5 trading days later (also 3,10 shown, 5 is the rule).
DIRECTION fixed ex ante: LONG gasoline (RB), heating oil (HO), WTI. NATGAS: ambiguous, reported both ways, not a rule. OJ long reported only.
COST: 0.30% round trip per trade (IG-type spread+slip, no financing for 5 days). BENCH: same-calendar-season (Jun-Nov) all-days 5d return mean.
PASS MARKS (answer 1 = made money): mean net 5d return >0, events>=20, positive in both halves split at median event year, excess vs bench >0.
Answer 2 (statistical): t of net returns, reported only; <100 events cannot be 'proven' -> paper tracking, not closing."""
import pandas as pd, numpy as np, sys
rows=[];ev=[]
cur=None
for l in open('data_hurdat/hurdat2.txt'):
    p=[x.strip() for x in l.split(',')]
    if l[:2]=='AL' and len(p)>=3 and len(p[0])==8: cur=(p[0],p[1]);fired={64:False,96:False};continue
    d,t=p[0],p[1];lat=float(p[4][:-1]);lon=-float(p[5][:-1]) if p[5][-1]=='W' else float(p[5][:-1]);w=int(p[6])
    for th in (64,96):
        if not fired[th] and w>=th and 20<=lat<=31 and -98<=lon<=-81.5:
            fired[th]=True;ev.append((cur[0],cur[1],pd.Timestamp(d),th,w))
ev=pd.DataFrame(ev,columns=['id','name','date','th','w'])
def load(n):
    x=pd.read_csv(f'data_commod/{n}.csv',index_col=0,parse_dates=True);return x['Close'].dropna()
out=[]
for th,lab in((64,'H'),(96,'M')):
    e=ev[ev.th==th]
    print(f'\n== Variant {lab} (>= {th}kt in Gulf box): {len(e)} storms {e.date.dt.year.min()}-{e.date.dt.year.max()}')
    for m in ('GASOLINE','HEATOIL','WTI','NATGAS','ORANGEJUICE'):
        s=load(m);idx=s.index
        for N in (3,5,10):
            r=[];yrs=[]
            for d in e.date:
                i=idx.searchsorted(d,side='right')   # first trading day strictly after event date
                if i+N>=len(idx) or idx[i]<=idx[0]+pd.Timedelta(days=1): continue
                if (idx[i]-d).days>5: continue
                r.append(s.iloc[i+N]/s.iloc[i]-1);yrs.append(d.year)
            if len(r)<5: continue
            r=np.array(r);yrs=np.array(yrs)
            sea=s[(s.index.month>=6)&(s.index.month<=11)]
            allr=(s.shift(-N)/s-1)[s.index.month.isin(range(6,12))].dropna()
            bench=allr.mean()
            sgn=1.0
            net=sgn*r-0.003
            med=np.median(yrs);h1=net[yrs<=med].mean();h2=net[yrs>med].mean()
            t=net.mean()/(net.std(ddof=1)/np.sqrt(len(net)))
            print(f'{m:11s} N={N:2d} n={len(r):2d} gross {r.mean()*100:+.2f}% net(long) {net.mean()*100:+.2f}% win {np.mean(net>0)*100:.0f}% halves {h1*100:+.2f}/{h2*100:+.2f} bench {bench*100:+.2f}% excess {(r.mean()-bench)*100:+.2f}% t {t:.2f}')
            out.append((lab,m,N,len(r),r.mean(),net.mean(),h1,h2,bench,t))
pd.DataFrame(out,columns='var mkt N n gross net h1 h2 bench t'.split()).to_csv('runs/research/checker400/reg_hurricane_gulf.csv',index=False)
