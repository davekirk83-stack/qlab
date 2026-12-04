"""Clean dip-book simulator written by the independent checker for doc 323 (4 Dec 2026): stop live from the entry day, funding every night held, no hidden TPS stop.
mode A = as traded; C = half out at the next open after the first up close (TPS ladder frozen); L = half out, TPS ladder continues."""
import numpy as np, pandas as pd, sys
DD="data_daily/"
MK={"US500":"SPX","NQ":"NDX","WALLST":"DJI","DAX":"DAX","FTSE":"FTSE","GOLD":"GOLD"}
FEE=0.5e-4; FUND=1.9e-4
def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+u/dn.replace(0,np.nan))
def load(f,dropflat=True):
    d=pd.read_csv(DD+f+".csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).normalize()
    d=d[["open","high","low","close"]].astype(float).dropna()
    if dropflat: d=d[d.high>d.low]
    pc=d.close.shift(); tr=pd.concat([d.high-d.low,(d.high-pc).abs(),(d.low-pc).abs()],axis=1).max(axis=1)
    d["atr"]=tr.rolling(20).mean(); d["ma"]=d.close.rolling(200).mean(); d["r2"]=rsi(d.close,2); d["r4"]=rsi(d.close,4); return d
def sim(d,book,mode,reg,tps_hard_stop=False,fund_last_night=True,log=None,entry_day_stop=True,reenter_after_stop=True):
    """mode: 'A' all-out; 'C' half at next open after first up close (TPS: ladder frozen after); 'L' = C but TPS ladder continues.
    Accounting in units of the instrument; capital = 1 per market, notional q at the entry fill."""
    o,h,l,c=(d[k].values for k in("open","high","low","close")); atr=d.atr.values; r2=d.r2.values; r4=d.r4.values
    up=(d.close>d.ma).values; n=len(d); pnl=np.zeros(n)
    units=0.0; cost_basis=0.0   # units held; sum(units*entry px) for average entry
    order=None; days=0; stop=None; halved=False; rungs=0; sigc=None
    tps=book=="TPS"; th=35 if book=="RSI4L" else 25
    for i in range(200,n):
        p=0.0
        # overnight move on what was held
        p+=units*(o[i]-c[i-1]); bought_today=False; stopped=False
        # orders at the open
        if order is not None:
            kind,q=order; order=None; bought_today=False
            if kind=="exit":
                p-=units*o[i]*FEE; units=0.0; cost_basis=0.0; stop=None; rungs=0; halved=False
            elif kind=="half":
                p-=0.5*units*o[i]*FEE; units*=0.5; cost_basis*=0.5; halved=True
            elif kind=="buy":
                first=units==0; bought_today=first
                units+=q/o[i]; cost_basis+=q; p-=q*FEE; rungs+=1
                if first:
                    days=0; halved=False
                    stop=(o[i]-3*atr[i-1]) if not tps else (o[i]*0.80 if tps_hard_stop else None)
        # intraday stop
        if units>0 and stop is not None and l[i]<=stop and (entry_day_stop or not bought_today):
            stopped=True
            fill=min(stop,o[i]); p+=units*(fill-o[i])-units*fill*FEE
            if log is not None: log.append((d.index[i],"stop"))
            units=0.0; cost_basis=0.0; stop=None; rungs=0; halved=False
        # open -> close
        p+=units*(c[i]-o[i])
        if units>0:
            days+=1; avg=cost_basis/units
            ex=(r4[i]>55 or days>=10) if not tps else (r2[i]>70 or days>=30 or c[i]<=0.85*avg)
            if ex: order=("exit",0)
            elif mode in("C","L") and not halved and c[i]>c[i-1]: order=("half",0)
            elif tps and rungs<4 and c[i]<sigc and (mode!="C" or not halved): order=("buy",(rungs+1)/10); sigc=c[i]
            if fund_last_night or order is None or order[0]!="exit":
                p-=units*c[i]*FUND*(0.5 if (not fund_last_night and order and order[0]=="half") else 1)
        else:
            sig=(reenter_after_stop or not stopped) and up[i] and reg[i] and ((r4[i]<th) if not tps else (r2[i]<25 and r2[i-1]<25))
            if sig: order=("buy",0.1 if tps else 1.0); sigc=c[i]
        pnl[i]=p
    return pd.Series(pnl,index=d.index)
def st(s):
    eq=(1+s).cumprod(); return eq.iloc[-1]**(252/len(s))-1,(eq/eq.cummax()-1).min(),(s.mean()/s.std()*np.sqrt(252) if s.std()>0 else 0)
ho=lambda s:s[s.index>="2016-01-01"]; trn=lambda s:s[(s.index>="2001-01-01")&(s.index<"2016-01-01")]
def build(dropflat=True,**kw):
    D={m:load(f,dropflat) for m,f in MK.items()}; spx=load("SPX"); su=spx.close>spx.ma
    out={}
    for book in("RSI4","RSI4L","TPS"):
        for mode in(("A","C","L") if book=="TPS" else ("A","C")):
            out[(book,mode)]=pd.DataFrame({m:sim(D[m],book,mode,su.reindex(D[m].index,method="ffill").fillna(False).values,**kw) for m in MK}).fillna(0.0)
    return out
def report(out,tag=""):
    for (book,mode),P in out.items():
        s=P.mean(axis=1); A=out[(book,"A")].mean(axis=1)
        line=f"{tag}{book:5s} {mode} "
        for lab,f in(("TR",trn),("HO",ho)):
            cg,dd,sh=st(f(s)); line+=f"| {lab} CAGR {cg*100:5.2f}% DD {dd*100:6.2f}% Sh {sh:4.2f} "
        k=ho(A).std()/ho(s).std(); cg,dd,sh=st(ho(s)*k); kt=trn(A).std()/trn(s).std(); cgt,ddt,_=st(trn(s)*kt)
        line+=f"| volmatch HO x{k:.2f} CAGR {cg*100:.2f}% DD {dd*100:.2f}% ; TR x{kt:.2f} CAGR {cgt*100:.2f}% DD {ddt*100:.2f}%"
        line+=" | mkt HO Sh "+" ".join(f"{st(ho(P[m]))[2]:.2f}" for m in MK)
        print(line)
if __name__=="__main__":
    out=build(); report(out); pd.to_pickle(out,"out.pkl")
    print("-- TPS with their undocumented 20% intraday stop"); report({k:v for k,v in build(tps_hard_stop=True).items() if k[0]=="TPS"})
    print("-- no funding on the night before a full exit / half on the half (their accounting)"); report(build(fund_last_night=False))
    print("-- stop inactive on entry day + no signal on stop day + their funding (= their mechanics)"); report(build(fund_last_night=False,entry_day_stop=False,reenter_after_stop=False,tps_hard_stop=True))
    print("-- only: stop inactive on entry day"); report(build(entry_day_stop=False))
    print("-- only: no new signal on the close of a stop day"); report(build(reenter_after_stop=False))
    print("-- keep flat bars (GOLD)"); report(build(dropflat=False))
