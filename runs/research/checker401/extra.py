from lib import *
import main, glob, random
idx={n:load_idx(n) for n in IDX}; fx=load_fx()
IC=(1.5e-4,.07,0.); FC=(2e-4,.01,.01)
for m in (3.5,4.5,5): main.show(f'idx T={m}',main.book(idx,*IC,mult=m),full=False)
# trend-following comparison: sign(close - 200d MA), same execution
def ma_book(mk,cost,fL,fS,mode):
    G=[];
    for k,df in mk.items():
        c=df.close; st=np.sign(c-c.rolling(200).mean()).fillna(0).values
        r=run(df,st,cost,fL,fS,mode=mode); G.append(r.g.rename(k))
    G=pd.concat(G,axis=1); return G.sum(axis=1)/G.notna().sum(axis=1).clip(lower=1)
for nm,mk,C,mode in (('IDX',idx,IC,'open'),('FX',fx,FC,'nextclose')):
    o=main.book(mk,*C,mode=mode); v=o['V1']['g']; m=ma_book(mk,*C,mode)
    mm=pd.concat([v,m],axis=1).resample('ME').sum()
    print(nm,'monthly corr Key V1 vs 200dMA L/S: %.2f'%mm.corr().iloc[0,1],' 200dMA gross IN %.1f OUT %.1f'%(stats(m,None,'2009-12-31')[0],stats(m,'2010')[0]))
    per=[('1976','1989'),('1990','1999'),('2000','2009'),('2010','2017'),('2018','2026'),('2024','2026')]
    print('   Key V1 gross/net by period:',' '.join(f"{a}-{b[2:]}: {stats(v,a,b+'-12-31')[0]:+.1f}/{stats(o['V1']['n'],a,b+'-12-31')[0]:+.1f}" for a,b in per if len(v.loc[a:b+'-12-31'])>200))
    mo=o['V1']['n'].loc['2010':].resample('ME').sum(); print('   OUT net monthly t %.2f'%(mo.mean()/mo.std()*len(mo)**.5))
# shares: random 100
random.seed(401)
fs=sorted(f for f in glob.glob(R+'data_stocks/*.csv.gz') if '.L.' not in os.path.basename(f)); print('n share files',len(fs))
sm={}
for f in random.sample(fs,100):
    d=pd.read_csv(f); d.columns=[x.lower() for x in d.columns]; d.index=pd.to_datetime(d['date']); d=d[['open','high','low','close']].dropna(); d=d[d.close>0]
    if len(d)>300: sm[os.path.basename(f)]=d
main.show('shares100 T=4',main.book(sm,5e-4,.07,.03))
