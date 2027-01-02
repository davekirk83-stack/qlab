"""Doc 565: Nikkei SQ-day opening fade. Rules: runs/research/sq_nikkei/RULES.md (committed before this ran)."""
import pandas as pd, numpy as np, glob, sys
OUT='runs/research/sq_nikkei/'
def load():
    fs=sorted(glob.glob('data_dukas/JPNIDXJPY_20*_1m.csv.gz'))
    d=pd.concat([pd.read_csv(f) for f in fs]+[pd.read_csv('data_dukas/JPNIDXJPY_fill_1m.csv.gz')])
    d['ts']=pd.to_datetime(d['ts']); d=d.drop_duplicates('ts',keep='first').sort_values('ts').set_index('ts')
    return d
def tdays():
    n=pd.read_csv('data_daily/N225.csv',index_col=0); idx=pd.to_datetime(n.index,utc=True).tz_localize(None).normalize()
    return set(idx)
def sq_dates(td, y0=2013, y1=2026):
    out=[]
    for y in range(y0,y1+1):
        for m in range(1,13):
            fr=[d for d in pd.date_range(f'{y}-{m:02d}-01',periods=31) if d.month==m and d.weekday()==4]
            d=fr[1]
            while d not in td: d-=pd.Timedelta(days=1)
            out.append((d,m in (3,6,9,12)))
    return out
def trade(d, day, T2=False):
    t0=day; pre=d.loc[t0-pd.Timedelta(minutes=60):t0-pd.Timedelta(minutes=1)]
    if len(pre)==0: return None
    ref=pre.close.iloc[-1]
    try:
        b4=d.loc[t0+pd.Timedelta(minutes=4)]; b5=d.loc[t0+pd.Timedelta(minutes=5)]
        ex=d.loc[t0+pd.Timedelta(minutes=(354 if T2 else 144))]
    except KeyError: return None
    s=b4.close-ref
    if s==0: return None
    side=-np.sign(s); e=b5.open; x=ex.close
    return dict(date=day.date(),s_bp=s/ref*1e4,entry=e,exit=x,gross_bp=side*(x/e-1)*1e4,side=int(side))
def run(d,days,T2=False):
    r=[]
    for day,major in days:
        t=trade(d,day,T2)
        if t: t['major']=major; r.append(t)
    return pd.DataFrame(r)
def stats(x,cost,label):
    if len(x)==0: print(f'{label}: n 0'); return
    net=x.gross_bp-cost; t=net.mean()/(net.std(ddof=1)/np.sqrt(len(net))) if len(net)>2 and net.std()>0 else np.nan
    print(f'{label}: n {len(net)} net {net.mean():+.1f}bp (t {t:.2f}) hit {(net>0).mean()*100:.0f}% worst {net.min():+.0f} gross {x.gross_bp.mean():+.1f}')
if __name__=='__main__':
    d=load(); td=tdays(); sq=sq_dates(td)
    sqd={day for day,_ in sq}
    sq=[(pd.Timestamp(day),m) for day,m in sq]
    for T2 in (False,True):
        r=run(d,sq,T2); r['year']=pd.to_datetime(r.date).dt.year
        if not T2: r.to_csv(OUT+'sq_trades.csv',index=False)
        print('=== exit', 'cash close 05:54' if T2 else 'AM close 02:24')
        for cost in (5,3,8):
            print('-- cost',cost)
            for lab,sel in (('MAJOR ALL',r.major),('MAJOR TRAIN 13-19',r.major&(r.year<=2019)),('MAJOR TEST 20-26',r.major&(r.year>=2020)),
                            ('ALL-MONTH ALL',r.major|~r.major),('ALL-MONTH TRAIN',(r.year<=2019)),('ALL-MONTH TEST',(r.year>=2020)),
                            ('MINOR ALL',~r.major)):
                stats(r[sel],cost,lab)
            if cost==5 and not T2:
                print('by year major net:',(r[r.major].groupby('year').gross_bp.mean()-5).round(1).to_dict())
                print('mirror (lead only) major TEST net:',(-(r[r.major&(r.year>=2020)].gross_bp)-5).mean().round(1))
    # controls: all other weekdays and other Fridays, same rule (cost 5)
    days=[d0 for d0 in pd.date_range('2013-01-02','2026-11-20') if d0.normalize() in td and d0.normalize() not in sqd]
    c=run(d,[(x,False) for x in days]); c['year']=pd.to_datetime(c.date).dt.year
    c['fri']=pd.to_datetime(c.date).dt.weekday==4
    print('=== CONTROLS (same rule, cost 5)')
    stats(c,5,'other days ALL'); stats(c[c.fri],5,'other Fridays'); stats(c[c.year>=2020],5,'other days TEST'); stats(c[c.fri&(c.year>=2020)],5,'other Fridays TEST')
    c.to_csv(OUT+'control_trades.csv',index=False)
