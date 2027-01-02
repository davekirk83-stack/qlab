import pandas as pd, numpy as np
x=pd.read_csv("data_alpaca/QQQ_1m.csv.gz",index_col=0); x.index=pd.to_datetime(x.index,utc=True,format="ISO8601"); ny=x.index.tz_convert("America/New_York"); x["d"]=ny.date; x["m"]=ny.hour*60+ny.minute; x=x[(x.m>=570)&(x.m<960)]
g=x.groupby("d"); D=pd.DataFrame({"o":g.open.first(),"h":g.high.max(),"l":g.low.min(),"c":g.close.last()}); D["rng"]=D.h-D.l
D["nr7"]=(D.rng==D.rng.rolling(7).min()).shift(1); D["nr4"]=(D.rng==D.rng.rolling(4).min()).shift(1)
D["stretch"]=np.minimum(D.o-D.l,D.h-D.o).rolling(10).mean().shift(1)
def run(mask,lab):
    out=[]
    for d in D.index[mask.fillna(False).values]:
        s=D.stretch[d]
        if not s==s or s<=0: continue
        b=x[x.d==d]; o=D.o[d]; up=o+s; dn=o-s; side=0; e=None
        H=b.high.values; L=b.low.values; C=b.close.values
        for i in range(len(b)):
            if side==0:
                if H[i]>=up and L[i]<=dn: break
                if H[i]>=up: side=1; e=up
                elif L[i]<=dn: side=-1; e=dn
            else:
                if side>0 and L[i]<=dn: out.append((d,(dn-e)/e*1e4-0.5)); side=9; break
                if side<0 and H[i]>=up: out.append((d,(e-up)/e*1e4-0.5)); side=9; break
        if side in (1,-1): out.append((d,(C[-1]-e)*side/e*1e4-0.5))
    v=pd.Series([a for _,a in out],index=pd.to_datetime([b for b,_ in out])); y=v.index.year
    f=lambda q: f"n {len(q):4d} {q.mean():+6.1f}bp t {q.mean()/q.std()*np.sqrt(len(q)):+4.1f} win {(q>0).mean():.0%}"
    print(f"{lab}: all {f(v)} | 2016-20 {f(v[y<=2020])} | 2021-26 {f(v[y>=2021])} | 2024-26 {f(v[y>=2024])} | per yr {len(v)/10.9:.0f} | sum {v.sum()/100:+.0f}%")
print("Crabel opening-range breakout (open +/- stretch, stop at the other side, out at the close), QQQ cash hours, 0.5bp")
run(D.nr7==True,"after NR7"); run(D.nr4==True,"after NR4"); run(pd.Series(True,index=D.index),"every day (control)"); run(~(D.nr7==True),"not after NR7")
