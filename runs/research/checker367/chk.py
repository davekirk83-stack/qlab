import pandas as pd, numpy as np, glob, sys
from pandas.tseries.holiday import USFederalHolidayCalendar
D='data_dukas/'
def load(m):
    fs=sorted(glob.glob(D+m+'_*1m.csv.gz')) if m=='USA30IDXUSD' else [D+m+'_1m.csv.gz',D+m+'_fill_1m.csv.gz']
    fs=[f for f in fs if 'fill' in f or '_1m' in f]
    df=pd.concat([pd.read_csv(f,usecols=['ts','close']) for f in fs])
    df['ts']=pd.to_datetime(df.ts,utc=True)
    df=df.drop_duplicates('ts').sort_values('ts')
    s=df.set_index('ts').close.tz_convert('America/New_York')
    return s
hol=USFederalHolidayCalendar().holidays('2019-12-01','2026-12-31')
def price(s,day,hh,mm):
    t=pd.Timestamp(f'{day} {hh:02d}:{mm:02d}').tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT')
    if pd.isna(t): return np.nan
    t0=t-pd.Timedelta(minutes=1)
    return s.get(t0,np.nan)
def stats(x):
    x=np.array(x,float);x=x[~np.isnan(x)]
    if len(x)<2:return (len(x),np.nan,np.nan)
    return len(x),x.mean(),x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))
def okdays(wd):
    out=[]
    for d in pd.date_range('2020-01-01','2026-11-27'):
        if d.dayofweek!=wd:continue
        wk=d-pd.Timedelta(days=d.dayofweek)
        if any((wk+pd.Timedelta(days=i)) in hol for i in range(3)) : continue
        out.append(d)
    return out
print('A')
for m in ['LIGHTCMDUSD','BRENTCMDUSD']:
    s=load(m)
    # spike check
    for lab,wd in [('Wed',2),('Tue',1)]:
        ds=okdays(wd)
        sm=[];wi=[]
        for d in ds:
            for hh,mm,L in [(10,30,'a')]:
                t=pd.Timestamp(f'{d.date()} 10:30').tz_localize('America/New_York')
                for off in range(-3,6):
                    pass
    # abs 1-min return by minute around 10:30 on wednesdays (summer, winter)
    r=s.pct_change().abs()*1e4
    for season,months in [('summer',[6,7,8]),('winter',[12,1,2])]:
        w=r[(r.index.dayofweek==2)&(r.index.month.isin(months))&(r.index.year>=2022)]
        h=w[(w.index.hour==10)&(w.index.minute>=25)&(w.index.minute<=35)]
        print(m,season,'mean|ret| bp by min 10:25-35',h.groupby(h.index.minute).mean().round(1).to_dict(),'UTC hr of 10:30',pd.Timestamp('2023-%02d-15 10:30'%months[0]).tz_localize('America/New_York').tz_convert('UTC').hour)
    for wdn,wd in [('WED',2),('PLACEBO',None)]:
        days=okdays(2) if wd==2 else [d for w in [0,1,3,4] for d in okdays(w)]
        rows=[]
        for d in days:
            ds=str(d.date())
            p0=price(s,ds,10,30);p1=price(s,ds,10,35);p2=price(s,ds,11,30);p3=price(s,ds,11,0)
            if np.isnan([p0,p1,p2,p3]).any():continue
            rows.append((d,(p1/p0-1)*1e4,(p2/p1-1)*1e4,(p3/p1-1)*1e4))
        df=pd.DataFrame(rows,columns=['d','r1','x1130','x1100']).set_index('d')
        tr=df[df.index.year<=2023]; k=tr.r1.abs().median()
        print(m,wdn,'k=%.1f'%k,'ndays',len(df))
        for ex in ['x1130','x1100']:
          for mode,sg in [('CONT',1),('FADE',-1)]:
            sel=df[df.r1.abs()>=k]
            g=sel[ex]*np.sign(sel.r1)*sg
            for per,mask in [('TRAIN',sel.index.year<=2023),('TEST',sel.index.year>=2024)]:
                n,mu,t=stats(g[mask]);print(f'  {ex} {mode} {per} n{n} gross{mu:.1f} net{mu-4:.1f} t{(mu-4)/(g[mask].std(ddof=1)/np.sqrt(n)) if n>1 else np.nan:.2f}')
            if wdn=='WED':
              for y in [2024,2025,2026]:
                gg=g[sel.index.year==y];print(f'     {y} n{len(gg)} net{gg.mean()-4:.1f}')
print('B')
exp=[]
for y in range(2019,2027):
    for mth in range(1,13):
        ny,nm=(y,mth+1) if mth<12 else (y+1,1)
        fr=[d for d in pd.date_range(f'{ny}-{nm:02d}-01',periods=31) if d.month==nm and d.dayofweek==4][2]
        if fr in hol: fr=fr-pd.Timedelta(days=1)
        e=fr-pd.Timedelta(days=30)
        if pd.Timestamp('2020-01-01')<=e<=pd.Timestamp('2026-11-27'): exp.append(e)
exp=sorted(set(exp));print(len(exp),[str(e.date()) for e in exp if e.year in(2024,2026)][:30], 'wd',set(e.dayofweek for e in exp))
for m in ['USA500IDXUSD','USATECHIDXUSD','USA30IDXUSD']:
    s=load(m)
    def run(days):
        rows=[]
        for d in days:
            ds=str(d.date())
            pc=np.nan
            for k in range(1,6):
                pdv=d-pd.Timedelta(days=k)
                pc=price(s,str(pdv.date()),16,0)
                if not np.isnan(pc):break
            p=price(s,ds,9,35);a=price(s,ds,11,0);b=price(s,ds,16,0)
            if np.isnan([pc,p,a,b]).any():continue
            g=(p/pc-1)*1e4
            sg=-np.sign(g)
            rows.append((d,sg*(a/p-1)*1e4,sg*(b/p-1)*1e4))
        return pd.DataFrame(rows,columns=['d','x1100','x1600']).set_index('d')
    other=[d for d in pd.date_range('2020-01-01','2026-11-27') if d.dayofweek==2 and d not in set(exp) and d not in hol]
    for lab,days in [('EXPIRY',exp),('OTHERWED',other)]:
        df=run(days)
        for ex in ['x1100','x1600']:
            out=[]
            for per,mask in [('TRAIN',df.index.year<=2023),('TEST',df.index.year>=2024)]:
                x=df[ex][mask];n=len(x);out.append(f'{per} n{n} gross{x.mean():.1f} net{x.mean()-1.5:.1f} t{(x.mean()-1.5)/(x.std(ddof=1)/np.sqrt(n)):.2f}')
            yr=[f'{y}:{df[ex][df.index.year==y].mean()-1.5:.1f}(n{(df.index.year==y).sum()})' for y in (2024,2025,2026)]
            print(m,lab,ex,' | '.join(out),yr)
