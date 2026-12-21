import pandas as pd, numpy as np
def L(n): return pd.read_csv(f'data_commod/{n}.csv',index_col=0,parse_dates=True)['Close'].dropna()
def run(a,b,lab,block=None,maxd=60,W=500):
    d=pd.concat([a,b],axis=1,keys=['pt','pd']).dropna()
    R=np.log(d.pt/d['pd']);mu=R.rolling(W).mean().shift(1);sd=R.rolling(W).std().shift(1)
    z=((R-mu)/sd).values;r=d.pct_change();pr=(r.pt-r['pd']).values;n=len(d);ix=d.index
    tr=[];i=0
    while i<n-2:
        if not np.isnan(z[i]) and abs(z[i])>2:
            pos=-1 if z[i]>0 else 1;e=i+1
            if block and abs(pr[e])>block: i+=1;continue
            # enter close e; earn pair returns from e+1; exit at close j when z crosses 0 (sign flips) or j-e>=60
            pnl=0;j=e
            while j<n-1:
                j+=1;pnl+=pos*pr[j]
                if np.sign(z[j])!=np.sign(z[i]) or j-e>=maxd:break
            tr.append((ix[e],ix[j],pos,pnl-0.006,j-e));i=j
        i+=1
    t=pd.DataFrame(tr,columns=['entry','exit','pos','net','days']);
    if not len(t):print(lab,'none');return t
    h=t.entry.median();m=t.net.mean()
    print(f'{lab}: n={len(t)} net/tr{m*100:+.2f}% total{t.net.sum()*100:+.1f}% win{(t.net>0).mean()*100:.0f}% halves{t[t.entry<=h].net.mean()*100:+.2f}/{t[t.entry>h].net.mean()*100:+.2f} t{m/(t.net.std(ddof=1)/np.sqrt(len(t))):.2f} meandays{t.days.mean():.0f} 60d-exits{(t.days>=60).sum()}')
    return t
t=run(L('ETF_PPLT'),L('ETF_PALL'),'ETF');print(t.to_string())
f=run(L('PLATINUM'),L('PALLADIUM'),'FUT all',block=.15)
print('FUT pre2010',len(f[f.entry<'2010']),f[f.entry<'2010'].net.mean()*100,f[f.entry<'2010'].net.sum()*100)
run(L('PLATINUM'),L('PALLADIUM'),'FUT noblock')
run(L('ETF_PPLT'),L('ETF_PALL'),'ETF, enter at t (close of signal)') if False else None
d=pd.concat([L('PLATINUM'),L('PALLADIUM')],axis=1,keys=['pt','pd']).dropna();pr=d.pct_change();pr=pr.pt-pr['pd']
print('fut |pair|>15% days:',(pr.abs()>.15).sum(), pr[pr.abs()>.15].round(2).to_dict())
