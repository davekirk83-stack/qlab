from lib import *
import sys
def book(mk, cost, fL, fS, mult=4, mode='open', pct=None, weekly=False, conf=0.5, n=20):
    res={}
    for k,df in mk.items():
        if weekly:
            w=df.resample('W-FRI').last().dropna(subset=['close'])
            if 'high' in df:
                w['high']=df.high.resample('W-FRI').max(); w['low']=df.low.resample('W-FRI').min()
            T=swingT(w,mult,n) if pct is None else np.r_[np.nan,w.close.values[:-1]*pct]
            sw=pd.Series(state(w.close.values,T,conf),index=w.index)
            # weekly state known at friday close -> map to last trading day of that week in daily index
            lastday=df.close.groupby(pd.Grouper(freq='W-FRI')).apply(lambda s:s.index[-1] if len(s) else pd.NaT).dropna()
            st=pd.Series(sw.reindex(lastday.index).values,index=lastday.values).reindex(df.index).ffill().fillna(0).values
        else:
            c=df.close.values
            T=swingT(df,mult,n) if pct is None else np.r_[np.nan,c[:-1]*pct]
            st=state(c,T,conf)
        o={}
        for nm,kw in (('V1',{}),('V3',dict(longonly=True)),('HOLD',dict(hold=True)),('HOLDfin',dict(hold=True))):
            r=run(df,st,cost,fL,fS,mode=mode,**kw)
            if nm=='HOLD': r['c']=0
            o[nm]=r
        res[k]=o
    out={}
    for nm in ('V1','V3','HOLD','HOLDfin'):
        G=pd.concat({k:res[k][nm].g for k in res},axis=1); C=pd.concat({k:res[k][nm].c for k in res},axis=1)
        TC=pd.concat({k:res[k][nm].tc for k in res},axis=1)
        # 1/N across markets that have started
        live=pd.concat({k:pd.Series(1.,index=res[k][nm].index) for k in res},axis=1).ffill()
        N=live.notna().sum(axis=1).clip(lower=1)
        out[nm]=dict(g=G.sum(axis=1)/N, n=(G.sum(axis=1)-C.sum(axis=1))/N, nofin=(G.sum(axis=1)-TC.sum(axis=1))/N)
    # round trips/yr
    tr=np.mean([ (np.abs(np.diff(np.sign(res[k]['V1'].pos.values)))>0).sum()/((res[k]['V1'].index[-1]-res[k]['V1'].index[0]).days/365.25) for k in res])
    out['flips']=tr
    return out
def show(lbl,o,split='2010-01-01',full=True):
    a='2009-12-31'
    s=f"{lbl:28s}"
    for nm in (('V1','V3','HOLD','HOLDfin') if full else ('V1','V3')):
        x=o[nm]
        s+=f" | {nm} IN n{stats(x['n'],None,a)[0]:+5.1f} g{stats(x['g'],None,a)[0]:+5.1f}  OUT n{stats(x['n'],split)[0]:+5.1f} g{stats(x['g'],split)[0]:+5.1f} nofin{stats(x['nofin'],split)[0]:+5.1f} dd{stats(x['n'])[1]:+4.0f}/{stats(x['n'],split)[1]:+4.0f}"
    print(s+f" | flips/yr {o['flips']:.2f}")
if __name__=='__main__':
    idx={n:load_idx(n) for n in IDX}; fx=load_fx()
    IC=(1.5e-4,.07,0.); FC=(2e-4,.01,.01)
    print('INDICES'); 
    show('T=4 open',book(idx,*IC))
    show('T=4 nextclose',book(idx,*IC,mode='nextclose'))
    show('T=4 sameclose(optimistic)',book(idx,*IC,mode='sameclose'))
    for m in (2,3,6): show(f'T={m}',book(idx,*IC,mult=m),full=False)
    show('pct 8/4',book(idx,*IC,pct=.08),full=False)
    show('pct 10/5',book(idx,*IC,pct=.10),full=False)
    show('weekly T=4x20wk',book(idx,*IC,weekly=True),full=False)
    show('weekly T=2x20wk',book(idx,*IC,weekly=True,mult=2),full=False)
    show('weekly pct 8/4',book(idx,*IC,weekly=True,pct=.08),full=False)
    print('FX')
    show('T=4 nextclose',book(fx,*FC))
    show('T=4 sameclose(optimistic)',book(fx,*FC,mode='sameclose'))
    for m in (2,3,6): show(f'T={m}',book(fx,*FC,mult=m),full=False)
    show('pct 8/4',book(fx,*FC,pct=.08),full=False)
    show('pct 4/2',book(fx,*FC,pct=.04),full=False)
    show('weekly T=4x20wk',book(fx,*FC,weekly=True),full=False)
    show('weekly T=2x20wk',book(fx,*FC,weekly=True,mult=2),full=False)
    show('weekly pct 8/4',book(fx,*FC,weekly=True,pct=.08),full=False)
