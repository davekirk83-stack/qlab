import pandas as pd, numpy as np
from check366 import *
cal,odd=calendar(); print('odd/early days excluded:',len(odd),sorted(odd)[:3],'...')
for nm,loader,step in [('QQQ',lambda:load_alp('QQQ'),5),('SPY',lambda:load_alp('SPY'),5),('USATECH',lambda:load_duk('USATECHIDXUSD'),1),('USA500',lambda:load_duk('USA500IDXUSD'),1)]:
    raw=loader(); print('\n###',nm,'rows',len(raw),'dup ts',raw.ts.duplicated().sum())
    t=index(raw); cl=t['close']
    # missing key bars on calendar days
    miss={}
    for lab,T in [('15:25/15:29 bar',930-step),('15:55/15:59 bar',960-step),('10:55/59',660-step),('11:25/29',690-step),('16:00 bar',960)]:
        miss[lab]=sum(1 for d in cal if (d,T) not in cl.index)
    print(' calendar days',len(cal),'missing bars',miss)
    # stale: ohlc flat & vol==0 around 15:30 on bars
    if step==5:
        v=t['vol']; z=sum(1 for d in cal if (d,930-step) in v.index and v.at[(d,930-step)]==0); print(' zero-vol 15:25 bars',z)
        # closing cross: 15:55 close vs 16:00 bar open
        gaps=[]
        for d in cal:
            if (d,955) in t.index and (d,960) in t.index: gaps.append((t.at[(d,960),'open']/t.at[(d,955),'close']-1)*1e4)
        g=np.array(gaps); print(f' 16:00-bar open vs 15:55 close: mean {g.mean():.2f}bp abs-mean {np.abs(g).mean():.2f}bp n={len(g)}; 16:00 bar vol/15:55 bar vol median', np.median([t.at[(d,960),'vol']/t.at[(d,955),'vol'] for d in cal if (d,960) in t.index and (d,955) in t.index]))
    else:
        flat=sum(1 for d in cal if (d,929) in t.index and t.at[(d,929),'open']==t.at[(d,929),'close']==t.at[(d,929),'high']==t.at[(d,929),'low'])
        print(' flat(1-tick) 15:29 bars',flat)
    r=pd.read_pickle(f'runs/research/checker366/{nm}_main.pkl')
    print(' days in trade table',len(r),' |r|>10%:',(r.r.abs()>0.1).sum(),' |mv|>5%:',(r.mv.abs()>0.05).sum(), 'max|r|',round(r.r.abs().max(),4))
    # day gap check: prev close from >3 calendar days ago
    d=pd.to_datetime(r.date); print(' gaps>4 cal days:',(d.diff().dt.days>4).sum())
    # whole sample k=1% and unconditional mean
    s=tier(r,0.01); print(' ALL years k=1%:',summ(s))
    te=r[pd.to_datetime(r.date)>='2024-01-01']; tr=r[pd.to_datetime(r.date)<'2024-01-01']
    print(f' unconditional 15:30->16:00 drift bp TRAIN {tr.mv.mean()*1e4:.2f} TEST {te.mv.mean()*1e4:.2f}')
    # split TEST by sign of r at k=1%
    s=tier(r,0.01); s=s[pd.to_datetime(s.date)>='2024-01-01']
    for sg in (1,-1):
        x=s[np.sign(s.r)==sg]; print(f'   TEST k=1% r sign {sg:+d}: n={len(x)} mean mv {x.mv.mean()*1e4:6.2f}bp (momentum gross {np.sign(x.r).mean()*x.mv.mean()*1e4:6.2f})')
    # bootstrap / permutation: block by month
    s2=s.copy(); s2['ym']=pd.to_datetime(s2.date).dt.to_period('M'); m=s2.groupby('ym').n.mean()
    print(f'   month-clustered: {len(m)} months, mean of monthly net {m.mean():.2f}, t {m.mean()/(m.std(ddof=1)/np.sqrt(len(m))):.2f}, share of months negative {(m<0).mean():.2f}')
    # leave-out top 5 worst days
    print('   TEST k=1% net excluding 5 worst & 5 best trades:',round(s.n.sort_values().iloc[5:-5].mean(),2))
# cross-source agreement on k=1% days
q=pd.read_pickle('runs/research/checker366/QQQ_main.pkl').set_index('date'); u=pd.read_pickle('runs/research/checker366/USATECH_main.pkl').set_index('date')
j=q[['r','mv']].join(u[['r','mv']],rsuffix='_u',how='inner'); print('\nQQQ vs USATECH: corr of r',round(j.r.corr(j.r_u),3),' corr of 15:30-16:00 move',round(j.mv.corr(j.mv_u),3),'n',len(j))
