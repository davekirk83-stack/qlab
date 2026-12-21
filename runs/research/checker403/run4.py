from sim import *
for tf,mb,m,exn in (("4h",48,2,"ma"),("1D",20,2,"ma"),("1D",20,2,"up")):
    T=[];B=[]
    for k in COST:
        x=ind(bars(k,tf)); c=x.close
        sig=(x.tu&(c<x.ma-m*x.sd)).values; ex=(c>=(x.ma if exn=="ma" else x.up)).values
        d=sim(x,k,sig,ex,1,2,mb).assign(mk=k); T.append(d)
        h=int(round(d.held.mean()))+1
        # yardstick: every trend-up bar, hold h bars, same costs approx (spread + financing via sim with no exit)
        never=np.zeros(len(x),bool)
        b=sim(x,k,x.tu.values,never,1,2,h).assign(mk=k); B.append(b)
    d=pd.concat(T); b=pd.concat(B)
    print(tf,exn,"DIP  ",summ(d),"held",round(d.held.mean(),1),"t",round(d.net.mean()/d.net.std()*len(d)**.5,2))
    print(tf,exn,"TREND",summ(b),"held",round(b.held.mean(),1))
    # cluster: distinct signal dates
    print("  distinct entry days",d.t.dt.date.nunique(),"of",len(d))
