from chk import *
import pickle
m,F,res,rules=pickle.load(open("s.pkl","rb")); cnt=F.sum(axis=1); c=spx()
# daily worst fall of MAJ (position by month) 1950-2026
pos=(~(cnt>=4)).astype(float).shift(1); pd_=pos.reindex(c.index.to_period("M")).set_axis(c.index); r=c.pct_change()
for lab,p in (("HOLD",1.0),("MAJ4",pd_)):
    x=(p*r)["1950":"2026-11"].fillna(0); eq=(1+x).cumprod(); print(lab,"daily worst fall %.1f%%"%((eq/eq.cummax()-1).min()*100))
for nm in ["BTC","ETH"]:
    cc=daily(nm); r=cc.pct_change(); print(nm,cc.index[0],cc.index[-1])
    f=pd.DataFrame({"F1":cc<cc.rolling(300).mean(),"F2":cc<cc.shift(365),"F3":cc.rolling(50).mean()<cc.rolling(200).mean(),"F4":cc<0.9*cc.rolling(365).max(),"F5":cc<cc.shift(182)})
    v=np.log(cc).diff().rolling(30).std(); f["F6"]=v>v.rolling(3650,min_periods=1825).quantile(0.8)
    kk=(f.sum(axis=1)>=4)
    for lab,step in (("weekly",7),("30d",30)):
        dec=pd.Series(np.nan,index=cc.index); dec.iloc[::step]=kk.iloc[::step].astype(float); dec=dec.ffill().fillna(0)
        p=(1-dec).shift(1); sw=p.diff().abs().fillna(0); ret=(p*r-sw*0.001).iloc[400:]
        eq=(1+ret.fillna(0)).cumprod(); hq=(1+r.iloc[400:].fillna(0)).cumprod(); yrs=len(ret)/365.25
        print(nm,lab,"read %.1f%%/yr dd %.0f%% | hold %.1f%%/yr dd %.0f%% | sw/yr %.1f inv %.0f%%"%((eq.iloc[-1]**(1/yrs)-1)*100,(eq/eq.cummax()-1).min()*100,(hq.iloc[-1]**(1/yrs)-1)*100,(hq/hq.cummax()-1).min()*100,sw.iloc[400:].sum()/yrs,p.iloc[400:].mean()*100))
    # monthly rule: bear episodes btc
    mm,FF,_,_=flags(cc); k=FF.sum(axis=1); print(pd.concat([mm.round(0),k],axis=1).loc["2021-10":"2023-03"].T.to_string())
