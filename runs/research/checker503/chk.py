import json, numpy as np, datetime as dt
d=json.load(open('/home/claude/qlab/data_etf/etf_flows_tftc_2026-12-29.json'))['days']
rows=[r for r in d if r.get('netFlowUsd') is not None and r.get('btcCloseUsd') is not None]
rows.sort(key=lambda r:r['date'])
n=len(rows); print('rows',len(d),'clean',n)
dates=[dt.date.fromisoformat(r['date'][:10]) for r in rows]
f=np.array([float(r['netFlowUsd']) for r in rows]); p=np.array([float(r['btcCloseUsd']) for r in rows])
z=np.full(n,np.nan)
for t in range(30,n):
    w=f[max(0,t-60):t]
    sd=w.std(ddof=1)
    if len(w)>=30 and sd>0: z[t]=(f[t]-w.mean())/sd
def per(s):
    return 'H1' if s<=dt.date(2025,6,30) else ('H2' if s<=dt.date(2026,10,22) else 'H3')
def sigs(kind):
    out=[]
    for t in range(n-1):
        if np.isnan(z[t]): continue
        if kind in('F1','F3'):
            if z[t]>=1: out.append((t,1))
            elif z[t]<=-1: out.append((t,-1))
        else:
            if z[t]<=-2: out.append((t,1))
    return out
def run(kind,h):
    tr=[];last=-1
    for t,s in sigs(kind):
        if t<=last: continue
        e=t+1;x=e+h
        if x>=n: continue
        last=x
        g=s*(p[x]/p[e]-1)*1e4
        nights=(dates[x]-dates[e]).days
        tr.append((dates[t],s,g,g-20-3*nights))
    return tr
def summ(tr,lab):
    if not tr: print(lab,'n=0');return
    g=np.array([a[2] for a in tr]);nt=np.array([a[3] for a in tr]);m=len(nt)
    t=nt.mean()/(nt.std(ddof=1)/np.sqrt(m)) if m>1 else float('nan')
    print(f'{lab:10s} n={m:3d} gross={g.mean():8.1f} net={nt.mean():8.1f} win={np.mean(nt>0)*100:5.1f}% t={t:5.2f}')
for kind,h in(('F1',1),('F3',3),('C',3)):
    tr=run(kind,h);print('==',kind,'hold',h)
    summ(tr,'ALL')
    for pr in('H1','H2','H3'): summ([a for a in tr if per(a[0])==pr],pr)
    summ([a for a in tr if a[1]==1],'long');summ([a for a in tr if a[1]==-1],'short')
print('== benchmark gross')
for h in(1,3):
    r=[(p[t+1+h]/p[t+1]-1)*1e4 for t in range(n-1-h)]
    print('hold',h,'n',len(r),'mean',round(np.mean(r),1))
print('== F3 signals no one-position, gross vs benchmark')
for h in(1,2,3,4,5,7):
    bm=np.mean([(p[t+1+h]/p[t+1]-1)*1e4 for t in range(n-1-h)])
    res=[]
    for lab,sg in(('long',1),('short',-1)):
        r=[sg*(p[t+1+h]/p[t+1]-1)*1e4 for t,s in sigs('F3') if s==sg and t+1+h<n]
        res.append(f'{lab} n={len(r)} gross={np.mean(r):7.1f} excess={np.mean(r)-(bm if sg==1 else -bm):7.1f}')
    print('h',h,'bm',round(bm,1),'|',' | '.join(res))
