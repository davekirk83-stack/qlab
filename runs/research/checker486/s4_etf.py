from common import *
tn=load_tn().close; tr=(tn/tn.shift(1)-1)*1e4
def show(lbl,x):
    x=np.asarray(x,float); m,t,n=st(x); print(f'{lbl:44s} mean {m:+6.1f}bp  t {t:5.1f}  n {n:3d}  win {np.mean(x>0):.0%}')
for s in ['IEF','TLT']:
    e=load_etf(s).close; er=(e/e.shift(1)-1)*1e4
    print('=====',s,e.index[0].date(),e.index[-1].date())
    b=blocks(e,3); show(s+' 3-sess gross (complete months)',b.bp); show(s+' net 1.5',b.bp-1.5)
    b2=blocks(e,3,drop_incomplete=False); show(s+' incl. incomplete Nov-26 (ends 27 Nov)',b2.bp-1.5)
    for a,bb in [(2016,2019),(2020,2026),(2021,2023),(2023,2026)]:
        show(f'{s} gross {a}-{bb}',b.bp[(b.index.year>=a)&(b.index.year<=bb)])
    # dividend estimate from prices: first session of month residual vs TN
    J=pd.concat([er.rename('e'),tr.rename('t')],axis=1,sort=True).dropna()
    ym=J.index.to_period('M'); J['first']=~ym.duplicated(); J['mo']=J.index.month
    beta=np.polyfit(J.t[~J['first']],J.e[~J['first']],1); J['res']=J.e-beta[0]*J.t
    base=J.res[~J['first']].mean()
    f=J[J['first']]
    print(f' beta vs TN {beta[0]:.2f}; mean residual normal days {base:+.2f}bp/day (= accrual+carry gap); first-session-of-month residual: Feb-Dec {f.res[f.mo!=1].mean():+.1f}bp (n {sum(f.mo!=1)}), Jan {f.res[f.mo==1].mean():+.1f}bp')
    div=-(f.res[f.mo!=1]-base)   # implied monthly distribution in bp of price
    yld=div.groupby(div.index.year).mean()*12/100
    print(' implied distribution yield %/yr by year (from ex-day price drops, noisy):',yld.round(1).to_dict())
    print(f' implied average yield {div.mean()*12/100:.2f}%/yr -> accrual per calendar day {div.mean()*12/365:.2f}bp')
    # accrual over each trade = yield_year * caldays/365 ; use smoothed overall + per-year
    cal=(b.exit-b.entry).dt.days
    y_all=div.mean()*12  # bp per year
    yy=yld.reindex(b.index.year).values*100; yy=np.where(np.isnan(yy),y_all,yy)
    acc=yy*cal.values/365
    print(f' calendar days held: mean {cal.mean():.2f}; accrual per trade mean {acc.mean():.1f}bp (flat-yield version {y_all*cal.mean()/365:.1f}bp)')
    show(s+' gross minus accrual (clean-price move)',b.bp-acc)
    show(s+' minus accrual, net 1.5',b.bp-acc-1.5)
    # is ex-date in window? check largest negative residual days in k<=2
    # same-month comparison with TN future
    t3=blocks(tn,3); c=pd.concat([b.bp.rename('etf'),t3.bp.rename('tn')],axis=1).dropna()
    show(' TN future same months gross',c.tn); print(f' corr ETF vs TN trade returns {c.etf.corr(c.tn):.2f}; ETF beta to TN {np.polyfit(c.tn,c.etf,1)[0]:.2f}; mean(ETF-acc)/mean(TN) = {(c.etf.mean()-acc[:len(c)].mean())/c.tn.mean():.2f}')
    # window length
    for kk in [1,2,3,4,5]:
        bk=blocks(e,kk); calk=(bk.exit-bk.entry).dt.days; show(f' {s} k={kk} gross minus accrual',bk.bp-y_all*calk/365)
    # unconditional 3-sess
    u=((e/e.shift(3)-1)*1e4).mean(); print(f' average any-3-session price return {u:+.1f}bp (includes ex-div drops)')
