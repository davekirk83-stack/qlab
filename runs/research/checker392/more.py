from eng import *
import pickle
ALL=FOUND+UNSEEN; FX3=['GBPUSD','EURUSD','AUDUSD']
S=pickle.load(open(D+'stress.pkl','rb')); base=S['base']; basec=S['basec']
pd.set_option('display.width',250)
print('== 1c DATA: weekdays Mon-Thu, bars with start 21:00-22:45 UTC (8 expected/day). missing per year; and median range ratio vs 18:00-20:45 slots')
for s in ALL:
    b=bars(s); b=b[b.index.dayofweek<4]
    days=pd.Series(1,index=b.index.normalize()).groupby(level=0).size()
    w=b[(b.index.hour>=21)&(b.index.hour<23)]
    cnt=w.groupby(w.index.normalize()).size().reindex(days.index,fill_value=0)
    miss=(8-cnt).groupby(cnt.index.year).sum(); nd=cnt.groupby(cnt.index.year).size()
    # which slots missing
    slot=w.groupby([w.index.hour,w.index.minute]).size()/len(days)
    print(NAME[s],'missing bars/yr:',' '.join(f"{y%100}:{m}/{8*nd[y]}" for y,m in miss.items()))
    print('   slot presence:',' '.join(f"{h:02d}{m:02d}:{v:.2f}" for (h,m),v in slot.items()))
print('\n== 1c range & wick asymmetry by slot (all weekdays). rng=median (H-L)/ATR-ish normalised by median range of 12:00-20:00 bars; dn=mean(open-low), up=mean(high-open) same units; n1m=mean # of 1m rows in bar')
for s in ALL:
    b=bars(s); m1=pd.read_pickle(D+f'm1_{s}.pkl')
    n1=m1.close.resample('15min').count().reindex(b.index)
    ref=(b.high-b.low)[(b.index.hour>=12)&(b.index.hour<20)].median()
    out=[]
    for h in (20,21,22,23):
        for mi in (0,15,30,45):
            x=b[(b.index.hour==h)&(b.index.minute==mi)]
            if len(x)==0: out.append(f"{h:02d}{mi:02d}: none"); continue
            out.append(f"{h:02d}{mi:02d}: rng {((x.high-x.low).median()/ref):.2f} dn {((x.open-x.low).mean()/ref):.2f} up {((x.high-x.open).mean()/ref):.2f} n1m {n1[x.index].mean():.0f}")
    print(NAME[s]); print('   '+'\n   '.join(' | '.join(out[i:i+4]) for i in range(0,16,4)))
print('\n== P&L by first-fill slot (UTC), spec spreads: L sum/n/mean ; S sum/n/mean')
for grp,g in (('FX3',FX3),('USDJPY',['USDJPY']),('IDX5',['USATECHIDXUSD','USA500IDXUSD','GBRIDXGBP','USA30IDXUSD','DEUIDXEUR']),('Gold',['XAUUSD'])):
    d=pd.concat([base[x] for x in g]); d['slot']=d.open.dt.strftime('%H%M')
    t=d.pivot_table(index='slot',columns='side',values='res',aggfunc=['sum','count','mean']).round(2)
    print(grp); print(t.to_string())
print('\n== FX3 long by first-fill slot split summer(US DST: rollover 21:00) / winter (22:00), spec spreads')
import zoneinfo
d=pd.concat([base[x] for x in FX3]); 
ny=d.open.dt.tz_localize('UTC').dt.tz_convert('America/New_York')
d['nyslot']=ny.dt.strftime('%H%M')
print(d.pivot_table(index='nyslot',columns='side',values='res',aggfunc=['sum','count','mean']).round(3).to_string())
print('\n== 3 pips (FX, data are x100 so 1 pip = 0.01 data units). pxmove is net of the spread actually charged')
for s in FX3+['USDJPY']:
    for lab,R in (('spec(≈zero cost)',base),('corrected',basec)):
        d=R[s]; pip=0.01
        p=d.pxmove/pip; yrs=(d.open.max()-d.open.min()).days/365.25
        print(f"{NAME[s]:7s} {lab:17s} n/yr {len(d)/yrs:5.1f} mean {p.mean():+5.2f} pips median {p.median():+5.2f} | L mean {p[d.side=='L'].mean():+5.2f} S mean {p[d.side=='S'].mean():+5.2f} | win% {100*(d.res>0).mean():.0f} | mean res {d.res.mean():+.4f}% | avg rungs {d.rungs.mean():.2f} spent {d.spent.mean():.2f}")
print('\n== 6 concentration (spec spreads | corrected)')
for lab,R in (('spec',base),('corr',basec)):
    for s in ALL:
        d=R[s]; tot=d.res.sum(); k=max(1,int(round(len(d)*0.01))); top=d.res.nlargest(k).sum(); bot=d.res.nsmallest(k).sum()
        yrs=d.groupby('yr').res.sum()
        print(f"{lab} {NAME[s]:7s} total {tot:+6.1f} top1%({k}) {top:+5.1f} = {100*top/tot if tot else 0:+5.0f}% of total; bottom1% {bot:+5.1f}; yrs+ {(yrs>0).sum()}/7; reasons "+' '.join(f"{r}:{n}/{v:+.1f}" for r,(n,v) in d.groupby('reason').res.agg(['count','sum']).iterrows()))
    for nm,g in (('FOUND',FOUND),('UNSEEN',UNSEEN),('FX3',FX3)):
        d=pd.concat([R[x] for x in g]); tot=d.res.sum(); k=int(round(len(d)*0.01)); print(f"{lab} pooled {nm} total {tot:+.1f} top1% ({k}) {d.res.nlargest(k).sum():+.1f}; top 5% {d.res.nlargest(5*k).sum():+.1f}; ex-AUDUSD total {d[d.sym!='AUDUSD'].res.sum():+.1f}")
print('\n== AUDUSD by year')
for lab,R in (('spec',base),('corr',basec),('corr true short',S['tsc'])):
    d=R['AUDUSD']; print(lab); print(d.pivot_table(index='yr',columns='side',values='res',aggfunc=['sum','count']).round(1).T.to_string())
d=base['AUDUSD']; print(d.nlargest(12,'res')[['open','close','side','res','reason','rungs','bars','pxmove']].to_string())
print(d.nsmallest(6,'res')[['open','close','side','res','reason','rungs','bars','pxmove']].to_string())
