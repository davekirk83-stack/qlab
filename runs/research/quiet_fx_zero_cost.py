import sys; sys.path.insert(0,'src/research'); import quiet_fx as Q, numpy as np, pandas as pd
rows=[]
for p in Q.PAIRS:
    q=Q.load(p,True)
    for s in 'ohlc':
        q['b'+s]=q['m'+s]; q['a'+s]=q['m'+s]
    for name,tr in (("A1",Q.test_a(q,Q.Q)),("A2",Q.test_a(q,Q.Q,True)),("A0busy",Q.test_a(q,Q.BUSY)),("C",Q.test_c(q,Q.Q))): rows+=[(name,p,t,r) for t,r,w in tr]
    if "USD" in p:
        b1,b2=Q.test_b(q,p); rows+=[("B1",p,t,r) for t,r,w in b1]+[("B2",p,t,r) for t,r,w in b2]
T=pd.DataFrame(rows,columns=['test','pair','t','r']); T['y']=T.t.dt.year
for n,x in T.groupby('test'):
    print(n,'n',len(x),'total %+.1f%%'%(100*x.r.sum()),'mean %+.2fbp'%(1e4*x.r.mean()), (100*x.groupby('pair').r.sum()).round(1).to_dict())
    print('   by year',(100*x.groupby('y').r.sum()).round(1).to_dict())
