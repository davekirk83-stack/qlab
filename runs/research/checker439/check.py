import pandas as pd, numpy as np
pd.set_option('display.width',250); pd.set_option('display.max_columns',30); pd.set_option('display.max_rows',200)
R='/home/claude/qlab/'
def fred(n):
    d=pd.read_csv(R+f'data_risk/{n}.csv'); d.columns=['d','v']; d['v']=pd.to_numeric(d['v'],errors='coerce')
    d=d[d.v>0].dropna(); return pd.Series(d.v.values,index=pd.to_datetime(d.d))
def yf(n):
    d=pd.read_csv(R+f'data_commod/{n}.csv',parse_dates=['Date']).set_index('Date'); return d[d.Close>0]
brent=fred('DCOILBRENTEU'); wti=fred('DCOILWTICO')
fut=yf('BRENT'); bno=yf('ETF_BNO'); uso=yf('ETF_USO'); gld=yf('ETF_GLD')
fut=fut[fut.index<='2026-12-21']; bno=bno[bno.index<='2026-12-21']; uso=uso[uso.index<='2026-12-21']
spx=pd.read_csv(R+'data_daily/SPX.csv',index_col=0); spx.index=pd.to_datetime(spx.index.str[:10]); spx=spx['close']
T=pd.Timestamp
# --- 2026 date
w=brent['2026-01-25':'2026-03-31']; r=w.pct_change()['2026-02-01':]
d26_max=r.idxmax(); d26_first=r[r>0.04].index[0]
print('2026 Feb-Mar Brent spot moves >3%:'); print((r[r.abs()>0.03]*100).round(2))
print('largest:',d26_max.date(),round(r.max()*100,2),' first >4%:',d26_first.date(),round(r[d26_first]*100,2))
print(brent['2026-02-20':'2026-03-25'].to_string())
BASE=['1990-08-02','2006-07-12','2011-02-21','2014-06-10','2019-09-16','2020-01-03','2022-02-24','2023-10-09','2024-04-15','2024-10-01','2025-06-13']
def onafter(s,d):
    i=s.index.searchsorted(T(d)); return i if i<len(s) else None
def table(s,dates,hs=(1,5,20,60),lag=0,exact=True):
    rows=[]
    for d in dates:
        d=T(d)
        if d<s.index[0] or d>s.index[-1]: continue
        i=onafter(s,d); real=(s.index[i]==d)
        row={'ev':d.date(),'used':s.index[i].date(),'real':real,'gapdays':(s.index[i]-s.index[i-1]).days,'day':(s.iloc[i]/s.iloc[i-1]-1)*100}
        j=i+lag
        for h in hs: row[f'f{h}']=(s.iloc[j+h]/s.iloc[j]-1)*100 if j+h<len(s) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)
def summ(t,name,cols=None):
    cols=cols or [c for c in t.columns if c=='day' or c.startswith('f')]
    out=[]
    for c in cols:
        x=t[c].dropna()
        out.append(f"{c}: avg {x.mean():+.2f} med {x.median():+.2f} up {int((x>0).sum())}/{len(x)} exbest {(x.sum()-x.max())/(len(x)-1):+.2f}")
    print(f'[{name}] n={len(t)} | '+' | '.join(out))
print('\n===== A. spot Brent, 12 events (2026 = largest rise)')
ev12=BASE+[str(d26_max.date())]
tA=table(brent,ev12); print(tA.round(2).to_string()); summ(tA,'A 12')
print('announced:'); print(table(brent,['1991-01-17','2003-03-20']).round(2).to_string())
print('\n===== 2. without 2026 / first>4%')
summ(table(brent,BASE),'A 11 no2026')
ev12b=BASE+[str(d26_first.date())]; tAb=table(brent,ev12b); print(tAb.tail(1).round(2).to_string()); summ(tAb,'A 12 first>4%')
# calendar check: weekday
print('weekday of events:',[(str(T(d).date()),T(d).day_name()[:3]) for d in ev12])
# gap-free on-the-day: compare with WTI and futures on day
print('WTI on same dates:'); tw=table(wti,ev12); print(tw[['ev','real','gapdays','day','f1','f5','f20','f60']].round(2).to_string()); summ(tw,'WTI 12')
# --- B closes
def stop_close(s,d,N,fixed=0.05,trail=None,incl_entry=True,fill='stop'):
    i=onafter(s,T(d)); E=s.iloc[i]; hi=E if incl_entry else -np.inf
    for k in range(1,N+1):
        if i+k>=len(s): return np.nan
        p=s.iloc[i+k]
        S=E*(1-fixed)
        if trail is not None and np.isfinite(hi): S=max(S,hi*(1-trail))
        if p<=S: return ((S if fill=='stop' else p)/E-1)*100
        hi=max(hi,p)
    return (p/E-1)*100
def Bsum(x,name):
    x=pd.Series(x).dropna(); print(f'  {name}: avg {x.mean():+.2f} win {int((x>0).sum())}/{len(x)} worst {x.min():+.1f} best {x.max():+.1f} exbest {(x.sum()-x.max())/(len(x)-1):+.2f}')
print('\n===== B. closes, spot')
for nm,evs in [('12 (max)',ev12),('11 no2026',BASE),('12 first>4%',ev12b)]:
    print(nm)
    for N in (5,):
        Bsum([stop_close(brent,d,N) for d in evs],f'fixed5 N{N} fill@stop')
        Bsum([stop_close(brent,d,N,fill='close') for d in evs],f'fixed5 N{N} fill@close')
        Bsum([stop_close(brent,d,N,trail=0.04,incl_entry=True) for d in evs],f'trail4 incl entry N{N} fill@stop')
        Bsum([stop_close(brent,d,N,trail=0.04,incl_entry=False) for d in evs],f'trail4 excl entry N{N} fill@stop')
        Bsum([stop_close(brent,d,N,trail=0.04,incl_entry=True,fill='close') for d in evs],f'trail4 incl entry N{N} fill@close')
        Bsum([stop_close(brent,d,N,trail=0.04,incl_entry=False,fill='close') for d in evs],f'trail4 excl entry N{N} fill@close')
        Bsum([stop_close(brent,d,N,fixed=9) for d in evs],f'no stop N{N}')
print('per event fixed/trail(incl)/trail(excl)/hold:')
for d in ev12: print(d, [round(v,2) for v in (stop_close(brent,d,5),stop_close(brent,d,5,trail=.04),stop_close(brent,d,5,trail=.04,incl_entry=False),stop_close(brent,d,5,fixed=9))])
# --- 3 tradeable
print('\n===== 3. tradeable')
for nm,evs in [('12max',ev12),('11no26',BASE),('12first',ev12b)]:
    for sn,s in [('spot',brent),('FUT',fut.Close),('BNO',bno['Adj Close']),('USO',uso['Adj Close'])]:
        t=table(s,evs); summ(t,f'{nm} {sn} enter@close',['day','f1','f5','f20','f60'])
        t2=table(s,evs,lag=1); summ(t2,f'{nm} {sn} enter NEXT close',['f5','f20','f60'])
print('spot restricted to the futures-era events (2011+):'); summ(table(brent,[d for d in ev12 if d>='2008']),'spot 2011+')
tf=table(fut.Close,ev12); print('FUT per event'); print(tf.round(2).to_string())
tb=table(bno['Adj Close'],ev12); print('BNO per event'); print(tb.round(2).to_string())
# open-to-close on event day for futures: how much of the day move was already gone by NY open of the fund
x=[]
for d in ev12:
    if T(d) in bno.index:
        i=bno.index.get_loc(T(d)); x.append((d,round((bno.Open.iloc[i]/bno.Close.iloc[i-1]-1)*100,2),round((bno.Close.iloc[i]/bno.Open.iloc[i]-1)*100,2)))
print('BNO event day: gap at open, open->close:',x)
# --- 4 widened
EXTRA=['2001-09-12','2002-04-08','2008-08-08','2011-03-21','2013-08-27','2017-06-05','2018-04-16','2019-06-13','2019-06-20','2021-05-10','2022-03-07','2024-01-12','2024-04-19']
print('\n===== 4. widened list')
tx=table(brent,EXTRA); print(tx.round(2).to_string()); summ(tx,'EXTRA 13 spot')
for nm,evs in [('25 (2026 max)',ev12+EXTRA),('24 no2026',BASE+EXTRA),('25 first>4%',ev12b+EXTRA)]:
    summ(table(brent,evs),nm+' spot'); summ(table(fut.Close,evs),nm+' FUT',['day','f1','f5','f20','f60'])
    Bsum([stop_close(brent,d,5) for d in evs],nm+' fixed5 closes'); Bsum([stop_close(brent,d,5,trail=.04) for d in evs],nm+' trail4 closes')
# baseline: unconditional 5d / 60d spot Brent return, and after any day up >4%
b=brent['1990':]
for h in (5,20,60):
    f=(b.shift(-h)/b-1)*100; rr=b.pct_change()
    print(f'baseline all days f{h}: avg {f.mean():+.2f} med {f.median():+.2f} up {100*(f>0).mean():.0f}% | after any day >+4% (n={int((rr>0.04).sum())}): avg {f[rr>0.04].mean():+.2f} med {f[rr>0.04].median():+.2f} up {100*(f[rr>0.04]>0).mean():.0f}%')
# --- 5 intraday stops on futures
def stop_intra(df,d,N,side=1,fixed=0.05,trail=None,usestop=True):
    i=onafter(df,T(d)) if False else df.index.searchsorted(T(d))
    E=df.Close.iloc[i]; ext=E; note=''
    for k in range(1,N+1):
        if i+k>=len(df): return np.nan,'short data'
        o,h,l,c=df.Open.iloc[i+k],df.High.iloc[i+k],df.Low.iloc[i+k],df.Close.iloc[i+k]
        if side==1:
            S=E*(1-fixed)
            if trail is not None: S=max(S,ext*(1-trail))
            if usestop and o<=S: return (o/E-1)*100,f'gap d{k} {df.index[i+k].date()}'
            if usestop and l<=S: return (S/E-1)*100,f'stop d{k} {df.index[i+k].date()}'
            ext=max(ext,c)
        else:
            S=E*(1+fixed)
            if trail is not None: S=min(S,ext*(1+trail))
            if usestop and o>=S: return (E/o-1)*100 if False else (1-o/E)*100,f'gap d{k} {df.index[i+k].date()}'
            if usestop and h>=S: return (1-S/E)*100,f'stop d{k} {df.index[i+k].date()}'
            ext=min(ext,c)
    return side*(c/E-1)*100,f'time d{N}'
print('\n===== 5. intraday stops, front future')
for nm,evs in [('10 fut-era (2026 max)',[d for d in ev12 if d>='2008']),('9 no2026',[d for d in BASE if d>='2008']),('10 first>4%',[d for d in ev12b if d>='2008']),('widened fut-era',[d for d in ev12+EXTRA if d>='2008'])]:
    print(nm)
    for N in (3,5,10):
        Bsum([stop_intra(fut,d,N,usestop=False)[0] for d in evs],f'N{N} hold no stop')
        Bsum([stop_intra(fut,d,N)[0] for d in evs],f'N{N} fixed5 intraday')
        Bsum([stop_intra(fut,d,N,trail=.04)[0] for d in evs],f'N{N} trail4 intraday')
        Bsum([stop_close(fut.Close,d,N) for d in evs],f'N{N} fixed5 closes(fut)')
        Bsum([stop_close(fut.Close,d,N,trail=.04) for d in evs],f'N{N} trail4 closes(fut)')
print('per event N5 fut: fixed / trail')
for d in [d for d in ev12 if d>='2008']: print(d, stop_intra(fut,d,5), stop_intra(fut,d,5,trail=.04))
# --- C
print('\n===== C. outbreak')
AL=['2003-03-12','2009-04-27','2014-08-08','2016-02-01','2022-07-25','2020-01-23','2020-02-24','2021-11-26']
ts=table(spx,AL,hs=(5,20,60)); tb_=table(brent,AL,hs=(5,20,60)); tb_.columns=['ev']+['B_'+c for c in tb_.columns[1:]]
print(ts.round(2).to_string()); print(tb_.round(2).to_string())
def short_close(s,d,N=20,fixed=.05,trail=.04,fill='stop'):
    i=onafter(s,T(d)); E=s.iloc[i]; lo=E
    for k in range(1,N+1):
        p=s.iloc[i+k]; S=min(E*(1+fixed),lo*(1+trail))
        if p>=S: return (1-(S if fill=='stop' else p)/E)*100,f'stop d{k} {s.index[i+k].date()}'
        lo=min(lo,p)
    return (1-p/E)*100,'time'
print('short on spot closes (fill@stop | fill@close):')
for d in AL: print(d,short_close(brent,d),short_close(brent,d,fill='close'))
print('short on FUT closes:')
for d in AL:
    if d>='2008': print(d,short_close(fut.Close,d),short_close(fut.Close,d,fill='close'))
print('short on FUT intraday highs (trail) | fixed only:')
for d in AL:
    if d>='2008': print(d,stop_intra(fut,d,20,side=-1,trail=.04),stop_intra(fut,d,20,side=-1))
print('BNO short closes:'); 
for d in AL:
    if d>='2011': print(d,short_close(bno['Adj Close'],d))
print(fut['2020-02-21':'2020-03-25'].round(2).to_string())
print(brent['2020-02-21':'2020-03-25'].to_string())
print('\n===== extras')
x=tA.f5; print('A f5 t-stat 12:',round(x.mean()/(x.std()/len(x)**.5),2),' sd',round(x.std(),2))
t25=table(brent,ev12+EXTRA); x=t25.f5; print('25 f5 t:',round(x.mean()/(x.std()/len(x)**.5),2),'ex 9/11 avg f5',round(x[t25.ev!=T('2001-09-12').date()].mean(),2),'f60',round(t25.f60[t25.ev!=T('2001-09-12').date()].mean(),2))
t24=table(brent,BASE+EXTRA); m=t24.ev!=T('2001-09-12').date(); print('24 no2026 ex 9/11 f5',round(t24.f5[m].mean(),2),'med',round(t24.f5[m].median(),2))
# day-move conditional: events where on-day move >+2% vs not (is it just 'big up day' momentum?)
for nm,t in [('12',tA),('25',t25)]:
    print(nm,'f5 when day>2%:',t.f5[t.day>2].mean().round(2),int((t.day>2).sum()),' else:',t.f5[t.day<=2].mean().round(2))
print('outbreak short, FUT intraday, trail width sensitivity (2020-02-24 / avg of 7 fut-era):')
for tr in (.04,.06,.08,.10,None):
    r=[stop_intra(fut,d,20,side=-1,trail=tr)[0] for d in AL if d>='2008']
    print(tr,[round(v,1) for v in r],'avg',round(np.mean(r),2),'avg ex 2020-02-24',round(np.mean([v for d,v in zip([d for d in AL if d>='2008'],r) if d!='2020-02-24']),2))
print('2020-03-06 close -> 03-09 open/low/close FUT:',fut.loc['2020-03-06','Close'],fut.loc['2020-03-09',['Open','High','Low','Close']].round(2).tolist(), 'gap %',round((fut.loc['2020-03-09','Open']/fut.loc['2020-03-06','Close']-1)*100,1))
print('spot 03-06 -> 03-09',brent['2020-03-06'],brent['2020-03-09'],round((brent['2020-03-09']/brent['2020-03-06']-1)*100,1))
# spx/brent 20d from 2020-02-24 on futures
i=fut.index.get_loc(T('2020-02-24')); print('FUT 20d from 2020-02-24',round((fut.Close.iloc[i+20]/fut.Close.iloc[i]-1)*100,1), fut.index[i+20].date())
# roll-jump sanity on futures in event windows: biggest close-to-open gaps
g=(fut.Open/fut.Close.shift()-1)*100
for d in [d for d in ev12 if d>='2008']:
    i=fut.index.searchsorted(T(d)); print(d,'max |overnight gap| next 10d',round(g.iloc[i+1:i+11].abs().max(),1))
# long sim: war long intraday with entry at NEXT close (slow) fut N5
for nm,evs in [('10',[d for d in ev12 if d>='2008'])]:
    r=[]
    for d in evs:
        i=fut.index.searchsorted(T(d)); r.append(stop_intra(fut,fut.index[i+1],5,trail=.04)[0])
    Bsum(r,'slow entry trail4 intraday N5'); 
