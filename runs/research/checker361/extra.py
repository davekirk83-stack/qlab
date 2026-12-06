import bt
from bt import *
d,m=load(); f=fill(); fd=set(f.ts.dt.date)
ma=main(); ma=ma[ma.ts>=pd.Timestamp('2023-12-15')].reset_index(drop=True); d0=to5(ma)
for nm,filt in (('G1',True),('G0',False)):
    t=run(d,m,filt)
    on=t.entry.dt.date.isin(fd)
    print(nm,'trades entered on fill-file dates: %d gross %.2f net %.2f | rest: %d gross %.2f net %.2f'%(on.sum(),t.pts[on].sum(),t.net[on].sum(),(~on).sum(),t.pts[~on].sum(),t.net[~on].sum()))
    ex=t.exit.dt.date.isin(fd)|on
    print('   entered or exited on fill dates: %d net %.2f'%(ex.sum(),t.net[ex].sum()))
    t0=run(d0,ma,filt); print('   MAIN-only data (no fill): trades %d gross %.2f net %.2f; delay>5: %d; held over >60min hole: %d gross %.2f'%(len(t0),t0.pts.sum(),t0.net.sum(),(t0.delay>5).sum(),(t0.maxgap>61).sum(),t0.pts[t0.maxgap>61].sum()))
    b=run(d,m,filt,mode='fav'); j=t.merge(b,on='sig',suffixes=('','_f')); print('   adv vs fav: common %d, differing outcome %d, sum diff %.2f'%(len(j),(j.pts!=j.pts_f).sum(),(j.pts_f-j.pts).sum()))
    print('   zero-minute/entry-at-15:55 flat trades (gross 0, daily_close, mins==0): %d cost %.2f'%(((t.mins==0)&(t.reason=='daily_close')).sum(),t.cost[(t.mins==0)&(t.reason=='daily_close')].sum()))
    g=t[(t.reason!='daily_close')&((t.pts<-50.001))]; print('   stop gapped through (loss worse than -50): %d, sum %.2f, worst %.2f'%(len(g),g.pts.sum(),t.pts.min()))
    g=t[(t.reason=='trail_stop')]; 
    s=t.sort_values('pts',ascending=False); print('   top 10 trades gross %.2f, top 30 %.2f, max %.2f; by reason gross:'%(s.pts.head(10).sum(),s.pts.head(30).sum(),s.pts.max()),t.groupby('reason').pts.sum().round(1).to_dict())
    print('   net by dir: long %.2f short %.2f | RTH-entry net %.2f (n %d) non-RTH net %.2f (n %d)'%(t.net[t.dir==1].sum(),t.net[t.dir==-1].sum(),t.net[t.cost==1.2].sum(),(t.cost==1.2).sum(),t.net[t.cost==2.2].sum(),(t.cost==2.2).sum()))
    print('   exit not on same NY trading session as expected (hold>1440min): %d'%((t.mins>1440).sum()))
    hrs=pd.DatetimeIndex(t.exit).tz_localize('UTC').tz_convert(NY)
    bt.TDSHIFT=0; t2=run(d,m,filt); bt.TDSHIFT=6
    print('   trading-day key = NY calendar midnight instead of 18:00: trades %d net %.2f'%(len(t2),t2.net.sum()))
    print('   yearly net:',t.groupby(t.entry.dt.year).net.sum().round(1).to_dict())
    mmn=t.groupby(t.entry.dt.to_period('M')).net.sum().round(0); print('   monthly net:',{str(k):v for k,v in mmn.items()})
