from chk import *
import pickle
m,F,res,rules=pickle.load(open("s.pkl","rb")); cnt=F.sum(axis=1); c=spx()
# stitch check
h=pd.read_csv(R+"data_hist/SPX_yahoo.csv",index_col=0,parse_dates=True)["Close"]; d=daily("SPX"); j=pd.concat([h,d],axis=1,join="inner"); print("overlap days",len(j),"max rel diff",((j.iloc[:,0]/j.iloc[:,1]-1).abs()).max())
print("Nov closes",c["2026-11-25":"2026-12-03"].round(0).to_dict(), "10m avg", m.iloc[-10:].mean())
# cash
g2=pd.read_csv(R+"data_macro/DGS2.csv",index_col=0,parse_dates=True)["DGS2"]; g2=pd.to_numeric(g2,errors="coerce").dropna(); g2m=g2.groupby(g2.index.to_period("M")).last()
sh=pd.read_csv(R+"data_hist/shiller_monthly.csv"); sh=sh[pd.to_numeric(sh.Date,errors="coerce").notna()]; dd=sh.Date.astype(float); y=dd.astype(int); mo=((dd-y)*100).round().astype(int).clip(1,12)
gs=pd.Series(pd.to_numeric(sh["Rate GS10"],errors="coerce").values,index=pd.PeriodIndex([f"{a}-{b:02d}" for a,b in zip(y,mo)],freq="M")); gs=gs[~gs.index.duplicated()]
rate=g2m.reindex(m.index).combine_first(gs.reindex(m.index)).ffill(); cash=(rate.shift(1)/100/12)   # yield at prior month-end earned over month
print("DGS2 from",g2m.index[0],"to",g2m.index[-1],"avg cash 1950-2026 %.2f%%"%(win(rate,"1950-01","2026-11").mean()))
for n in ["HOLD","F1","MAJ4","k>=3","k>=5"]:
    ret,pos,sw=follow(m,rules[n],cash=cash); print("with cash",n,fmt(stats(win(ret,"1950-01","2026-11"),pos,sw)), "| eras", " ".join(f"{stats(win(ret,a,e))['g']:+.1f}" for a,e in [("1950-01","1979-12"),("1980-01","1999-12"),("2000-01","2012-12"),("2013-01","2026-11")]))
# half cash (bills below 2y/10y): 
for n in ["MAJ4","F1"]:
    ret,pos,sw=follow(m,rules[n],cash=cash*0.75); print("with 75% of proxy",n,fmt(stats(win(ret,"1950-01","2026-11"))))
# variants
def sm(F,cnt,k=4):
    b=[];s=False
    for t in F.index:
        if not s: s=bool(cnt[t]>=k)
        else: s=bool(F.F1[t]) or False
        b.append(s)
    return pd.Series(b,index=F.index)
V={"MAJ4":cnt>=4,"MAJ4&F1 (need F1 on)":(cnt>=4)&F.F1,"enter>=4, exit when F1 off":sm(F,cnt),"enter>=4 exit<=2":None,"F1 or >=4":(cnt>=4)|F.F1}
b=[];s=False
for t in F.index:
    s = (cnt[t]>=4) if not s else (cnt[t]>=3); b.append(bool(s))
V["enter>=4 exit<=2"]=pd.Series(b,index=F.index)
for n,bb in V.items():
    ret,pos,sw=follow(m,bb); print(f"{n:28s} 1950-2026 {fmt(stats(win(ret,'1950-01','2026-11'),pos,sw))} || 1929-49 {fmt(stats(win(ret,'1929-03','1949-12')))}")
# out-spells for MAJ4: exit price vs re-entry price
bear=cnt>=4; bb=win(bear,"1949-12","2026-11"); sp=[];st=None
for t in bb.index:
    if bb[t] and st is None: st=t
    if not bb[t] and st is not None: sp.append((st,t,m[t]/m[st]-1)); st=None
sp=pd.DataFrame(sp,columns=["out","in","mkt_move"]); print("MAJ out-spells",len(sp),"re-entered higher:",(sp.mkt_move>0).sum(),"median move %.1f%%"%(sp.mkt_move.median()*100),"mean %.1f%%"%(sp.mkt_move.mean()*100))
print(sp.assign(mkt_move=(sp.mkt_move*100).round(1)).to_string())
# worst years relative to hold
yr=lambda r:(1+r).groupby(r.index.year).prod()-1
dy=(yr(res["MAJ4"][0])-yr(res["HOLD"][0])).loc[1950:2026]; print("worst rel years",(dy.nsmallest(8)*100).round(0).to_dict()); print("best rel years",(dy.nlargest(8)*100).round(0).to_dict())
# fast crashes daily
for a,e in [("1987-07","1988-12"),("2019-12","2021-03"),("1929-08","1930-01"),("1937-01","1943-01")]:
    print(pd.concat([m.round(1),(m.pct_change()*100).round(1),cnt,F.F1.astype(int)],axis=1,keys=["close","ret","cnt","F1"]).loc[a:e].T.to_string())
# 1934-49 dd where
eq=(1+win(res["MAJ4"][0],"1934-02","1949-12")).cumprod(); ddd=eq/eq.cummax()-1; print("MAJ 34-49 trough",ddd.idxmin(),ddd.min(), "peak",eq[:ddd.idxmin()].idxmax())
# other markets
names="NDX RUT DJI DAX FTSE CAC N225 HSI STOXX50 TSX ASX KOSPI IBEX SMI AEX BTC ETH".split(); better=0; bg=0;rows=[]
for nm in names:
    cc=daily(nm); mm,FF,VV,_=flags(cc); k=FF.sum(axis=1); start="2001-01" if nm not in("BTC","ETH") else str(mm.index[13])
    out=[]
    for bb in (pd.Series(False,index=mm.index),k>=4,FF.F1,k>=3):
        ret,pos,sw=follow(mm,bb); out.append(stats(ret[ret.index>=pd.Period(start,"M")],pos,sw))
    hs,ms,f1,k3=out; ok=ms['score']>hs['score']; rows.append((nm,ok,ms['g']>hs['g'],f1['score']>hs['score'],ms['score']>f1['score']))
    print(f"{nm:8s} from {start} to {mm.index[-1]} hold {hs['g']:+.1f}/{hs['dd']:.0f} sc {hs['score']:.2f} | MAJ {ms['g']:+.1f}/{ms['dd']:.0f} sc {ms['score']:.2f} inv {ms['inv']:.0f}% sw {ms['sw']:.1f} | F1 {f1['g']:+.1f}/{f1['dd']:.0f} sc {f1['score']:.2f} | k3 {k3['g']:+.1f}/{k3['dd']:.0f}  {'BETTER' if ok else 'worse'}")
r_=pd.DataFrame(rows,columns=["n","maj>hold score","maj>hold growth","f1>hold score","maj>f1 score"]).set_index("n"); print("15 indices:",r_.iloc[:15].sum().to_dict()," crypto:",r_.iloc[15:].to_dict())
# SPX same window
for n in ["HOLD","MAJ4","F1"]: print("SPX 2001-2026",n,fmt(stats(win(res[n][0],"2001-01","2026-11"))))
# BTC weekly decisions with daily flags scaled? simple: weekly decision using same daily-defined flags F3,F4,F6 and month-defs converted to days (210d avg,365d,182d)
for nm in ["BTC","ETH"]:
    cc=daily(nm); r=cc.pct_change(); 
    f=pd.DataFrame({"F1":cc<cc.rolling(300).mean(),"F2":cc<cc.shift(365),"F3":cc.rolling(50).mean()<cc.rolling(200).mean(),"F4":cc<0.9*cc.rolling(365).max(),"F5":cc<cc.shift(182)})
    v=np.log(cc).diff().rolling(30).std(); f["F6"]=v>v.rolling(3650,min_periods=1825).quantile(0.8)
    kk=f.sum(axis=1)
    for lab,step in (("weekly",7),("monthly-ish 30d",30)):
        dec=(kk>=4).iloc[::step].reindex(cc.index).ffill().fillna(False); pos=(~dec).astype(float).shift(1); sw=pos.diff().abs().fillna(0); ret=(pos*r-sw*0.001).iloc[400:]
        eq=(1+ret.fillna(0)).cumprod(); hq=(1+r.iloc[400:].fillna(0)).cumprod(); yrs=len(ret)/365.25
        print(nm,lab,"read %.1f%%/yr dd %.0f%% | hold %.1f%%/yr dd %.0f%% | sw/yr %.1f inv %.0f%%"%((eq.iloc[-1]**(1/yrs)-1)*100,(eq/eq.cummax()-1).min()*100,(hq.iloc[-1]**(1/yrs)-1)*100,(hq/hq.cummax()-1).min()*100,sw.iloc[400:].sum()/yrs,pos.iloc[400:].mean()*100))
