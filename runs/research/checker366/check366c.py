import pandas as pd, numpy as np, datetime as dtm
from check366 import *
cal,odd=calendar()
hol=[(1,1),(1,20),(2,17),(4,10),(5,25),(7,3),(9,7),(11,26),(11,27),(12,24),(12,25)]
hol={dtm.date(2020,m,d) for m,d in hol}
cal2=set(cal)|{d.date() for d in pd.bdate_range('2020-01-02','2020-12-31') if d.date() not in hol}
cal2.add(dtm.date(2020,12,31)); print('cal2',len(cal2))
for nm,sym in [('USATECH','USATECHIDXUSD'),('USA500','USA500IDXUSD')]:
    t=index(load_duk(sym)); sp=pd.Timestamp('2024-01-01')
    print('\n####',nm,'incl 2020')
    r=trades(t,1,cal2,930,960); report(nm+' MAIN',r,sp)
    p=trades(t,1,cal2,660,690); report(nm+' PLACEBO 11:00',p,sp,ks=(0.01,))
    p2=trades(t,1,cal2,870,900); report(nm+' PLACEBO 14:30',p2,sp,ks=(0.01,))
    s=tier(r,0.01); print(' ALL',summ(s),' 2020-only',summ(s[s.year==2020]))
    # fade net
    te=s[pd.to_datetime(s.date)>=sp]; print(' TEST fade (reverse) net bp:',round((-te.g-COST).mean(),2))
    s3=tier(r,0.01); print(' TEST 3x cost net', round(te.g.mean()-4.5,2))
for nm,sym in [('QQQ','QQQ'),('SPY','SPY')]:
    t=index(load_alp(sym)); p2=trades(t,5,cal,870,900); report(nm+' PLACEBO 14:30->15:00',p2,pd.Timestamp('2024-01-01'),ks=(0.01,))
