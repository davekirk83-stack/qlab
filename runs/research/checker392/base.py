from eng import *
import pickle,time
res={}
t0=time.time()
for grp,name in ((FOUND,'FOUND'),(UNSEEN,'UNSEEN')):
    tot=[]
    for s in grp:
        d=both(s); res[s]=d; tot.append(d)
        n,a,b=AB(d)
        l=d[d.side=='L']; sh=d[d.side=='S']
        yrs=d.groupby('yr').res.sum()
        print(f"{NAME[s]:7s} n={n:4d} A {a:+6.1f} B {b:+6.1f} | L A {l[l.per=='A'].res.sum():+6.1f} B {l[l.per=='B'].res.sum():+6.1f} S A {sh[sh.per=='A'].res.sum():+6.1f} B {sh[sh.per=='B'].res.sum():+6.1f} | yrs+ {(yrs>0).sum()}/{len(yrs)} "+' '.join(f"{y%100}:{v:+.1f}" for y,v in yrs.items()),flush=True)
    t=pd.concat(tot)
    print(name,'pooled A %+.1f (%d) B %+.1f (%d)'%(t[t.per=='A'].res.sum(),(t.per=='A').sum(),t[t.per=='B'].res.sum(),(t.per=='B').sum()),time.time()-t0,flush=True)
pickle.dump(res,open(D+'base.pkl','wb'))
