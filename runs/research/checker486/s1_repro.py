from common import *
tn=load_tn(); print(tn.index[0],tn.index[-1],len(tn))
print('sessions per year',tn.groupby(tn.index.year).size().to_dict())
r=blocks(tn.close,3); r['net']=r.bp-1.5
def show(lbl,x): m,t,n=st(x); print(f'{lbl:22s} mean {m:+6.1f}bp t {t:4.1f} n {n} win {np.mean(np.asarray(x)>0):.0%}')
y=r.index.year
show('TN 2000-12',r.net[y<=2012]); show('TN 2013-26',r.net[y>=2013]); show('TN 2013-19',r.net[(y>=2013)&(y<=2019)])
show('TN 2020-26',r.net[y>=2020]); show('TN last36',r.net.iloc[-36:]); show('TN all',r.net)
# rank among 3-session blocks by end position (off=0..17)
res=[]
for off in range(18):
    b=blocks(tn.close,3,off); res.append((off,)+st(b.bp-1.5)+st(b.bp[b.index.year>=2013]-1.5)[:2])
print('off mean t n | 2013+ mean t')
for a in sorted(res,key=lambda z:-z[1]): print(a[0],f'{a[1]:+.1f} {a[2]:.1f} {a[3]} | {a[4]:+.1f} {a[5]:.1f}')
for s in ['IEF','TLT']:
    e=load_etf(s); b=blocks(e.close,3); show(s+' gross',b.bp); show(s+' net1.5',b.bp-1.5); print(e.index[0],e.index[-1],b.index[-1])
r.to_csv('tn_blocks.csv')
