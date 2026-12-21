from a import *
def sg(x): return pd.Series(np.where(x,1.0,-1.0),index=x.index)
def ccomp(c):
    m200=c.rolling(200).mean(); s=sg(c>m200)+sg(c.rolling(50).mean()>m200)+sg(c>c.rolling(140).mean())+sg(c>c.shift(30))+sg(c>c.shift(90))
    return s.where(m200.notna())
def scomp(c):
    m200=c.rolling(200).mean(); s=sg(c>m200)+sg(c.rolling(50).mean()>m200)+sg(c>c.shift(252))
    return s.where(m200.notna()&c.shift(252).notna())
def stats(r,ann):
    eq=(1+r).cumprod(); yrs=len(r)/ann; return eq.iloc[-1]**(1/yrs)-1, r.mean()/r.std()*np.sqrt(ann), (eq/eq.cummax()-1).min()
def bt(name,c,s,a,b,ann=365):
    r=c.pct_change(); pos=(s>0).astype(float).shift(1)
    m=(c.index>=a)&(c.index<=b)&s.shift(1).notna(); r=r[m]; pos=pos[m]
    if len(r)<300: print(name,"too short"); return None
    sw=pos.diff().abs().fillna(0); g=pos*r; n=g-sw*0.001
    H=stats(r,ann); G=stats(g,ann); N=stats(n,ann)
    print(f"{name:22s} {r.index[0].date()}..{r.index[-1].date()} hold {H[0]*100:+6.1f}%/yr Sh {H[1]:.2f} DD {H[2]*100:.0f}% | trend {G[0]*100:+6.1f}% Sh {G[1]:.2f} DD {G[2]*100:.0f}% | 10bp {N[0]*100:+6.1f}% Sh {N[1]:.2f} DD {N[2]*100:.0f}% | in mkt {pos.mean()*100:.0f}% switches/yr {sw.sum()/(len(r)/ann):.1f}")
    return H,N
btc=ld("BTC"); eth=ld("ETH"); print("ETH",eth.index[0],eth.index[-1])
bt("BTC 2015-2020",btc,ccomp(btc),"2015","2020-12-31"); bt("BTC 2021-2026",btc,ccomp(btc),"2021","2027"); bt("ETH 2018-2026",eth,ccomp(eth),"2018","2027"); bt("ETH 2021-2026",eth,ccomp(eth),"2021","2027")
res=[]
for coin in "ADA AVAX BNB BTC DOGE ETH LINK LTC SOL XRP".split():
    d=pd.read_csv(R+f"data_binance/{coin}USDT_5m.csv.gz"); d["t"]=pd.to_datetime(d["t"],unit="ms")
    c=d.set_index("t")["o"]; c=c[(c.index.hour==0)&(c.index.minute==0)]; c=c[~c.index.duplicated()].asfreq("D").ffill()  # open at 00:00 = close of prior day
    x=bt(f"{coin} binance",c,ccomp(c),"2020","2027")
    if x: res.append((coin,x))
    bt(f"{coin} 2021-",c,ccomp(c),"2021","2027")
print("alts: DD ratio trend/hold:",", ".join(f"{k} {x[1][2]/x[0][2]:.2f}" for k,x in res)); print("Sharpe better:",sum(x[1][1]>x[0][1] for k,x in res),"/",len(res),"CAGR better:",sum(x[1][0]>x[0][0] for k,x in res))
h=hist("SPX"); h=h[h.index>="1948"]; s=scomp(h)
for a,b in (("1950","2027"),("1950","1999-12-31"),("2000","2012-12-31"),("2013","2027")): bt("SPX "+a+"-"+b[:4],h,s,a,b,252)
ndx=ld("NDX"); bt("NDX 2001-2026",ndx,scomp(ndx),"2001","2027",252); bt("NDX 2013-2026",ndx,scomp(ndx),"2013","2027",252)
# price index only (no dividends, no cash interest) noted.
