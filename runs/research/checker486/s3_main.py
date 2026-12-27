from common import *
rng=np.random.default_rng(486)
tn=load_tn(); c=tn.close; ret=(c/c.shift(1)-1)*1e4
ym=c.index.to_period('M'); pos=pd.Series(np.arange(len(c)),index=c.index)
k=pos.groupby(ym).transform('max')-pos
D=pd.DataFrame({'ret':ret,'k':k,'gap':(tn.open/c.shift(1)-1)*1e4,'intra':(c/tn.open-1)*1e4,'ym':ym})
def show(lbl,x):
    x=np.asarray(x,float); m,t,n=st(x); print(f'{lbl:34s} mean {m:+6.1f}bp  t {t:5.1f}  n {n:3d}  win {np.mean(x>0):.0%}')
print('=== 2. ROLLS ===')
# roll day per quarter month = largest |gap| among k in 3..10
rolls=[]
for m,g in D[D.index.month.isin([3,6,9,12])].groupby('ym'):
    g2=g[(g.k>=0)&(g.k<=12)]
    i=g2.gap.abs().idxmax(); rolls.append((m,i,int(g2.k[i]),g2.gap[i],g2.ret[i]))
R=pd.DataFrame(rolls,columns=['m','date','k','gap','ret']).set_index('m')
print('largest |overnight gap| day in each quarter month: position k (0=last session) counts:',R.k.value_counts().sort_index().to_dict())
print('median gap bp by era: 2000-12 %.0f, 2013-19 %.0f, 2020-26 %.0f'%(R.gap[R.index.year<=2012].median(),R.gap[(R.index.year>=2013)&(R.index.year<=2019)].median(),R.gap[R.index.year>=2020].median()))
print('quarter months whose biggest gap is at k<=3:'); print(R[R.k<=3].round(1).to_string())
W=D[D.k<=2]
print('all window days (k<=2) with |overnight gap|>25bp:'); print(W[W.gap.abs()>25][['k','gap','ret']].round(1).to_string())
# non-quarter months: any gap day anywhere bigger than 40
NQ=D[~D.index.month.isin([3,6,9,12])]
print('non-quarter-month days with |gap|>40bp: n=',(NQ.gap.abs()>40).sum(), 'of which k<=3:',((NQ.gap.abs()>40)&(NQ.k<=3)).sum())
print(NQ[(NQ.gap.abs()>40)][['k','gap','ret']].round(1).to_string())
# cross-check with IEF 2016+: residual of TN daily ret vs IEF
ief=load_etf('IEF').close; ir=(ief/ief.shift(1)-1)*1e4
J=pd.concat([D,ir.rename('ief')],axis=1).dropna()
b=np.polyfit(J.ief,J.ret,1)[0]; J['res']=J.ret-b*J.ief
print(f'IEF cross-check 2016+: beta {b:.2f}, resid sd {J.res.std():.1f}bp; window-day residuals |res|>25bp:')
print(J[(J.k<=2)&(J.res.abs()>25)][['k','ret','ief','res','gap']].round(1).to_string())
print('mean residual on window days (k<=2): %.2f bp/day; by k:'%J[J.k<=2].res.mean(), J[J.k<=3].groupby('k').res.mean().round(2).to_dict())
r=blocks(c,3); r['q']=r.index.month.isin([3,6,9,12]); r['yr']=r.index.year; r['mo']=r.index.month
# intraday-only and gap-only decomposition
r['intra']=D[D.k<=2].groupby('ym').intra.sum().reindex(r.index); r['gapsum']=D[D.k<=2].groupby('ym').gap.sum().reindex(r.index)
print('\nGROSS figures from here unless stated (subtract 1.5bp for the claim cost basis)')
for era,(a,bb) in {'2000-12':(2000,2012),'2013-26':(2013,2026),'all':(2000,2026)}.items():
    s=r[(r.yr>=a)&(r.yr<=bb)]
    show(era+' all months',s.bp); show(era+' quarter-end (3,6,9,12)',s.bp[s.q]); show(era+' non-quarter',s.bp[~s.q])
    show(era+' pre-quarter (2,5,8,11)',s.bp[s.mo.isin([2,5,8,11])]); show(era+' other (1,4,7,10)',s.bp[s.mo.isin([1,4,7,10])])
    show(era+' open->close only (no gaps)',s.intra.dropna()); show(era+' overnight gaps only',s.gapsum.dropna())
    bad=set(R[R.k<=3].index)|set(W[W.gap.abs()>25].ym)
    show(era+' excl months w/ roll or >25bp gap in/next to window',s.bp[~s.index.isin(bad)])
print('by calendar month, 2000-26 / 2013-26 (mean bp, t)')
for mo in range(1,13):
    a=r.bp[r.mo==mo]; b2=r.bp[(r.mo==mo)&(r.yr>=2013)]
    print(f' {mo:2d}: {st(a)[0]:+6.1f} (t {st(a)[1]:4.1f}, n {len(a)})   2013+: {st(b2)[0]:+6.1f} (t {st(b2)[1]:4.1f}, n {len(b2)})')
print('by year (sum bp gross, n, wins):')
print(r.groupby('yr').bp.agg(['sum','mean','count',lambda x:(x>0).sum()]).round(1).to_string())
tot=r.bp.sum(); top=r.bp.sort_values(ascending=False)
print(f'total {tot:.0f}bp; top 5 trades {top.iloc[:5].sum():.0f}bp ({top.iloc[:5].sum()/tot:.0%}); top 5: {[(str(i),round(v)) for i,v in top.iloc[:5].items()]}')
show('all, trimmed top/bottom 5 trades',r.bp.sort_values().iloc[5:-5]); print('median trade bp: all %.1f, 2013+ %.1f, 2020+ %.1f, last36 %.1f'%(r.bp.median(),r.bp[r.yr>=2013].median(),r.bp[r.yr>=2020].median(),r.bp.iloc[-36:].median()))
ys=r.groupby('yr').bp.sum(); print('positive years %d of %d; 2013+ %d of %d'%((ys>0).sum(),len(ys),(ys[ys.index>=2013]>0).sum(),(ys.index>=2013).sum()))

print('\n=== 4. STATISTICS ===')
def clus_t(s):
    # year-clustered t for mean
    g=s.groupby(s.index.year); n=len(s); m=s.mean(); G=g.ngroups
    u=g.apply(lambda x:(x-m).sum()); v=(u**2).sum()/n**2*G/(G-1); return m/np.sqrt(v)
def boot(s,B=20000):
    x=s.values; n=len(x); mm=x[rng.integers(0,n,(B,n))].mean(1)
    yrs=s.index.year.values; uy=np.unique(yrs); by=[x[yrs==y] for y in uy]
    my=np.array([np.concatenate([by[j] for j in rng.integers(0,len(uy),len(uy))]).mean() for _ in range(4000)])
    return np.percentile(mm,[2.5,97.5]),(mm<=0).mean(),np.percentile(my,[2.5,97.5]),(my<=0).mean()
for era,(a,bb) in {'2000-26':(2000,2026),'2000-12':(2000,2012),'2013-26':(2013,2026),'2020-26':(2020,2026),'2023-26':(2023,2026)}.items():
    s=r.bp[(r.yr>=a)&(r.yr<=bb)]; ci,p,ciy,py=boot(s)
    print(f'{era}: gross mean {s.mean():+.1f} plain t {st(s)[1]:.1f} year-clustered t {clus_t(s):.1f} | iid boot 95% [{ci[0]:+.1f},{ci[1]:+.1f}] P(mean<=0) {p:.4f} | year-block boot [{ciy[0]:+.1f},{ciy[1]:+.1f}] P {py:.4f}')
# roll-clean daily returns: zero the roll day return (identified above) for benchmark & permutation
Dc=D.copy(); Dc.loc[R.date,'ret']=Dc.loc[R.date,'ret']-R.gap.values   # remove the roll gap only
cc=(1+Dc.ret.fillna(0)/1e4).cumprod()
print('unconditional (roll-gap-removed) mean daily ret bp: all %.2f, 2000-12 %.2f, 2013-26 %.2f, 2021-23 %.2f'%tuple(Dc.ret[(Dc.index.year>=a)&(Dc.index.year<=b)].mean() for a,b in [(2000,2026),(2000,2012),(2013,2026),(2021,2023)]))
r3=(cc/cc.shift(3)-1)*1e4
for era,(a,bb) in {'2000-26':(2000,2026),'2000-12':(2000,2012),'2013-26':(2013,2026),'2013-19':(2013,2019),'2020-26':(2020,2026),'2021-23 (bear)':(2021,2023),'2023-26':(2023,2026),'2024-26':(2024,2026)}.items():
    s=r.bp[(r.yr>=a)&(r.yr<=bb)]; u=r3[(r3.index.year>=a)&(r3.index.year<=bb)].mean()
    print(f'{era:15s} month-end 3-sess gross {s.mean():+6.1f} (t {st(s)[1]:4.1f}, n {len(s)}) | avg any 3-sess {u:+5.1f} | excess {s.mean()-u:+6.1f}')
# permutation: random window end position within month
ccs=cc; posm=pos.groupby(ym); last=posm.max(); first=posm.min()
def perm(a,bb,kk=3,B=5000):
    ms=[m for m in r.index if a<=m.year<=bb]
    arr=cc.values; out=np.zeros(B); act=0
    L=np.array([last[m] for m in ms]); F=np.array([first[m] for m in ms])
    act=np.mean(arr[L]/arr[L-kk]-1)*1e4
    for i in range(B):
        e=rng.integers(F+kk-1,L+1)   # window wholly inside the month (entry at close before first in-window session)
        e=np.maximum(e,kk); out[i]=np.mean(arr[e]/arr[e-kk]-1)*1e4
    return act,out.mean(),(out>=act).mean()
for era,(a,bb) in {'2000-26':(2000,2026),'2000-12':(2000,2012),'2013-26':(2013,2026),'2020-26':(2020,2026),'2023-26':(2023,2026)}.items():
    act,pm,p=perm(a,bb); print(f'permutation {era}: actual (roll-clean) {act:+.1f}bp, random-position mean {pm:+.1f}, P(random>=actual) {p:.4f}')
# fixed-position rank on roll-clean series
print('3-session blocks by end offset on ROLL-CLEAN series (mean bp gross, t): all | 2013+')
arr=cc
for off in range(18):
    b=blocks(cc,3,off); print(f' off {off:2d}: {st(b.bp)[0]:+6.1f} ({st(b.bp)[1]:4.1f}) | {st(b.bp[b.index.year>=2013])[0]:+6.1f} ({st(b.bp[b.index.year>=2013])[1]:4.1f})')
print('window length (sessions before month end), gross mean bp / t / per-session:')
for kk in [1,2,3,4,5,6,8]:
    b=blocks(c,kk); line=f' k={kk}:'
    for a,bb in [(2000,2026),(2000,2012),(2013,2026),(2020,2026),(2023,2026)]:
        s=b.bp[(b.index.year>=a)&(b.index.year<=bb)]; line+=f'  {a}-{str(bb)[2:]} {s.mean():+5.1f} (t {st(s)[1]:4.1f})'
    print(line)
print('per-session mean by k (0=last day), gross bp:')
for a,bb in [(2000,2012),(2013,2019),(2020,2026),(2023,2026)]:
    s=D[(D.index.year>=a)&(D.index.year<=bb)&(D.k<=5)].groupby('k').ret.agg(['mean',lambda x:x.mean()/x.std()*np.sqrt(len(x))]).round(1)
    print(f' {a}-{bb}:',{int(i):(v['mean'],v.iloc[1]) for i,v in s.iterrows()})

print('\n=== 5. DECAY ===')
roll=r.bp.rolling(60).mean(); rt=r.bp.rolling(60).apply(lambda x:st(x)[1])
print('rolling 60-trade (5y) gross mean bp / t, at each Dec (and latest):')
for i in list(r.index[(r.mo==12)&(r.yr>=2005)])+[r.index[-1]]: print(f' to {i}: {roll[i]:+5.1f}  t {rt[i]:4.1f}')
for a in [2021,2022,2023,2024,2025]:
    s=r.bp[r.yr>=a]; print(f'since Jan {a}: gross {s.mean():+.1f} t {st(s)[1]:.1f} n {len(s)} win {np.mean(s>0):.0%} median {s.median():+.1f}')
print('last 12 trades gross:',[(str(i),round(v)) for i,v in r.bp.iloc[-12:].items()])

print('\n=== 6. IG TRADEABILITY (assumed round-trip cost 3.5bp of price; also 3 and 4) ===')
def path(s,cost):
    n=s-cost; eq=n.cumsum(); dd=(eq-eq.cummax().clip(lower=0)); 
    run=0;mx=0
    for v in n: run=run+1 if v<0 else 0; mx=max(mx,run)
    yy=n.groupby(n.index.year).sum()
    return n.mean(),st(n)[1],n.mean()*12,n.min(),str(n.idxmin()),yy.min(),int(yy.idxmin()),mx,dd.min(),str(dd.idxmin())
for era,(a,bb) in {'2000-26':(2000,2026),'2013-26':(2013,2026),'2020-26':(2020,2026),'2023-26':(2023,2026)}.items():
    s=r.bp[(r.yr>=a)&(r.yr<=bb)]
    for cost in [3.0,3.5,4.0]:
        p=path(s,cost)
        print(f'{era} cost {cost}: net/trade {p[0]:+.1f}bp (t {p[1]:.1f}), per yr {p[2]:+.0f}bp = {p[2]/100:.2f}% = £{p[2]/10:.1f} per £1,000; worst trade {p[3]:.0f} ({p[4]}); worst yr {p[5]:.0f} ({p[6]}); longest losing run {p[7]}; max drawdown {p[8]:.0f}bp (trough {p[9]})')
print('trade sd bp: all %.0f, 2013+ %.0f; annual sd of yearly sums 2013+: %.0f'%(r.bp.std(),r.bp[r.yr>=2013].std(),r.bp[r.yr>=2013].groupby(r.yr).sum().std()))
r.to_csv('tn_blocks.csv')
