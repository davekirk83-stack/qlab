import sys; sys.path.insert(0,"/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker369")
from core import *; import pickle
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
B=pickle.load(open(S+"/base.pkl","rb")); d,sl=B["d"],B["sl"]; c,o,h,l=(d[k].values for k in ("close","open","high","low")); idx=d.index
A20=atr(d,20).values; A14=atr(d,14).values; sd14=d.close.pct_change().rolling(14).std().values
nights=np.r_[0,np.diff(idx.values).astype("timedelta64[D]").astype(int)]
con=sl.any(axis=1).values; tt=sl["TT"].values; con4=sl[["D7","CRSI","3DHL","R3"]].any(axis=1).values
POT,PX=373.0,c[-1]; print("last close",PX,"ATR20",round(A20[-1],1),f"({A20[-1]/PX:.2%})","ATR14",round(A14[-1],1),"sd14",round(sd14[-1],4))
TH5=0.02*POT/(0.01*5)/PX; TH2=0.02*POT/(0.01*2)/PX; THS=0.02*POT/0.01/PX
print(f"fit thresholds at pot £{POT}, price {PX:.0f}: 5ATR allowed if ATR<= {TH5*PX:.1f} pts ({TH5:.2%}); 2ATR fallback until ATR<= {TH2*PX:.1f} pts ({TH2:.2%}); TT 3sd stop allowed if stop<= {THS*PX:.0f} pts ({THS:.2%}, sd<={THS/3:.2%})")
def sim(on, stopfn, mode="reenter", spread=0.5, rate=0.07, start="2000-01-03"):
    """on[i]: target held after close i. stopfn(i)->(stop distance in pts or None for no stop, or 'skip'). Returns daily net return series, trades df."""
    n=len(c); r=np.zeros(n); held=False; ent=None; stop=None; blocked=False; T=[]; i0=idx.get_loc(pd.Timestamp(start)); skips=0
    for i in range(i0,n):
        if held:
            fin=rate*nights[i]/365.0; r[i]-=fin
            if stop is not None and l[i]<=stop:
                px=min(o[i],stop); r[i]+=px/c[i-1]-1; T.append((idx[ent],idx[i],c[ent],px,"stop",stopm)); held=False
                if mode=="wait": blocked=True
            else:
                r[i]+=c[i]/c[i-1]-1
                if not on[i]: T.append((idx[ent],idx[i],c[ent],c[i],"rule",stopm)); held=False
        if not on[i]: blocked=False
        if (not held) and on[i] and not blocked:
            # entry at close i (a fresh signal, or the runner re-entering after a stop / skipped day)
            s=stopfn(i)
            if isinstance(s,str): skips+=1; continue
            dist,stopm=s; held=True; ent=i; stop=None if dist is None else c[i]-dist; r[i]-=spread/c[i] if spread!="bp" else 1e-4
    if held: T.append((idx[ent],idx[-1],c[ent],c[-1],"open",stopm))
    t=pd.DataFrame(T,columns=["ent","ex","pe","px","why","m"]); t["nights"]=(t.ex-t.ent).dt.days
    t["n"]=t.px/t.pe-1-(spread/t.pe if spread!="bp" else 1e-4)-rate*t.nights/365.0; t["pts"]=t.px-t.pe-(spread if spread!="bp" else 0)-rate*t.nights/365.0*t.pe
    return pd.Series(r,index=idx).loc[start:],t,skips
def summ(lab,r,t,a="2000-01-03",b=None,skips=0):
    b=b or idx[-1]; r=r.loc[a:b]; t=t[(t.ent>=a)&(t.ent<=b)]; eq=(1+r).cumprod(); yrs=(pd.Timestamp(b)-pd.Timestamp(a)).days/365.25; yr=r.groupby(r.index.year).sum()
    return dict(lab=lab,period=f"{str(a)[:4]}-{str(b)[:4]}",trades=len(t),stops=int((t.why=="stop").sum()),stop_pct=round(100*(t.why=="stop").mean(),1),win=round(100*(t.n>0).mean(),1),mean_pct=round(100*t.n.mean(),3),
        ann_pct=round(100*(eq.iloc[-1]**(1/yrs)-1),2),sum_pct=round(100*r.sum(),1),maxdd=round(100*(eq/eq.cummax()-1).min(),1),worst_tr=round(100*t.n.min(),2),yrs_pos=f"{(yr>0).sum()}/{len(yr)}",skips=skips)
def fitcon(i):
    a=A20[i]/c[i]
    if a<=TH5: return (5*A20[i],5)
    if a<=TH2: return (2*A20[i],2)
    return "skip"
def fittt(i):
    s=3*sd14[i]
    if s<=THS: return (s*c[i],3)
    s2=min(s,2*A20[i]/c[i])
    if s2<=THS: return (s2*c[i],2)
    return "skip"
L10=idx[-1]-pd.DateOffset(years=10)+pd.Timedelta(days=1)
V=[("CON no stop",con,lambda i:(None,0),"reenter"),("CON 5xATR20 (runner: re-enter next close)",con,lambda i:(5*A20[i],5),"reenter"),("CON 5xATR20 (stay out till flat)",con,lambda i:(5*A20[i],5),"wait"),
   ("CON 5xATR14 re-enter",con,lambda i:(5*A14[i],5),"reenter"),
   ("CON 3xATR20 re-enter",con,lambda i:(3*A20[i],3),"reenter"),
   ("CON 2xATR20 re-enter",con,lambda i:(2*A20[i],2),"reenter"),("CON 2xATR20 stay out",con,lambda i:(2*A20[i],2),"wait"),("CON 2xATR14 re-enter",con,lambda i:(2*A14[i],2),"reenter"),
   ("CON live fit() (5ATR / 2ATR if ATR>%.2f%% / skip)"%(100*TH5),con,fitcon,"reenter"),
   ("CON 1xATR20 re-enter",con,lambda i:(1*A20[i],1),"reenter"),
   ("CONexTue no stop",con4,lambda i:(None,0),"reenter"),("CONexTue 5xATR20",con4,lambda i:(5*A20[i],5),"reenter"),("CONexTue 2xATR20",con4,lambda i:(2*A20[i],2),"reenter"),
   ("TT no stop",tt,lambda i:(None,0),"reenter"),("TT 3-sigma stop",tt,lambda i:(3*sd14[i]*c[i],3),"reenter"),("TT live fit()",tt,fittt,"reenter"),("TT 2xATR20",tt,lambda i:(2*A20[i],2),"reenter")]
rows=[]; keep={}
for lab,on,fn,mode in V:
    r,t,sk=sim(on,fn,mode); keep[lab]=(r,t)
    for a,b in [("2000-01-03",None),("2000-01-03","2009-12-31"),("2010-01-01","2019-12-31"),("2020-01-01",None),(L10,None)]: rows.append(summ(lab,r,t,a,b,sk))
R=pd.DataFrame(rows); R.loc[R.period.str.startswith("2016"),"period"]="last10y"; print(R.to_string(index=False))
# what the stop does trade by trade: stopped trades in 2xATR vs their no-stop outcome
r0,t0=keep["CON no stop"]; r2,t2=keep["CON 2xATR20 re-enter"]; r5,t5=keep["CON 5xATR20 (runner: re-enter next close)"]
for nm,tx in [("2xATR",t2),("5xATR",t5)]:
    st=tx[tx.why=="stop"]; print(f"\n{nm}: {len(st)} stop-outs; mean loss on stopped legs {100*st.n.mean():.2f}%; gap-through (fill at open below stop) {int((st.px<st.pe-st.m*0-1e-9).sum()) if 0 else ''}")
    print(" stop-outs per year:",st.groupby(st.ex.dt.year).size().to_dict())
# of the original no-stop CON trades, how many touched a 2 ATR stop intratrade and what did they finally make without a stop
hit=[];
for _,x in t0.iterrows():
    i=idx.get_loc(x.ent); j=idx.get_loc(x.ex); s=c[i]-2*A20[i]; s5=c[i]-5*A20[i]
    hit.append((l[i+1:j+1].min()<=s if j>i else False, l[i+1:j+1].min()<=s5 if j>i else False))
t0["hit2"],t0["hit5"]=zip(*hit)
for k in ("hit2","hit5"):
    x=t0[t0[k]]; print(f"no-stop CON trades that traded through {k[-1]} ATR below entry at some point: {len(x)} of {len(t0)} ({100*len(x)/len(t0):.1f}%); their final no-stop result: mean {100*x.n.mean():.2f}%, {100*(x.n>0).mean():.0f}% ended positive, sum {100*x.n.sum():.1f}% ; 2 ATR stop level = {-2*100*np.nanmean(A20[2000:]/c[2000:]):.2f}% avg")
print("ATR20/price distribution since 2000: ",pd.Series(A20/c,index=idx).loc["2000":].describe(percentiles=[.5,.9,.95,.99]).round(4).to_dict())
a=pd.Series(A20/c,index=idx).loc["2000":]; ce=pd.Series(con,index=idx).loc["2000":]
print(f"share of all days with ATR%>{TH5:.2%} (2ATR fallback zone): {100*(a>TH5).mean():.1f}%; >{TH2:.2%} (skip): {100*(a>TH2).mean():.2f}%; last 10y: {100*(a.loc[L10:]>TH5).mean():.1f}%; last 12m {100*(a.iloc[-252:]>TH5).mean():.1f}%")
rf,tf=keep[[k for k in keep if k.startswith("CON live fit")][0]]; print("live fit CON trades by stop multiple:",tf.groupby("m").agg(n=("n","size"),mean=("n",lambda x:100*x.mean()),sum=("n",lambda x:100*x.sum()),stops=("why",lambda x:(x=="stop").sum())).round(2).to_dict("index"))
# the same high-ATR entries taken with 5 ATR instead, and with no stop
t5=keep["CON 5xATR20 (runner: re-enter next close)"][1]
hi=lambda t:t[[A20[idx.get_loc(e)]/c[idx.get_loc(e)]>TH5 for e in t.ent]]
for nm in ["CON no stop","CON 5xATR20 (runner: re-enter next close)","CON 2xATR20 re-enter"]:
    x=hi(keep[nm][1]); print(f"entries made when ATR%>{TH5:.2%}: {nm}: n {len(x)} mean {100*x.n.mean():.3f}% sum {100*x.n.sum():.1f}% stops {(x.why=='stop').sum()} worst {100*x.n.min():.1f}%")
rt,ttf=keep["TT live fit()"]; print("TT live fit by stop type:",ttf.groupby("m").agg(n=("n","size"),mean=("n",lambda x:100*x.mean()),sum=("n",lambda x:100*x.sum())).round(2).to_dict("index"))
tt0=keep["TT no stop"][1]; print("TT no-stop net sum by year, top:", (100*tt0.groupby(tt0.ent.dt.year).n.sum()).round(1).sort_values().to_dict())
x=tt0[~tt0.ent.dt.year.isin([2008,2020])]; print(f"TT ex-2008 & ex-2020: n {len(x)} mean net {100*x.n.mean():.3f}% t {x.n.mean()/x.n.std()*np.sqrt(len(x)):.2f} sum {100*x.n.sum():.1f}% (all: {100*tt0.n.sum():.1f}%)")
x=t0[~t0.ent.dt.year.isin([2008,2020])]; print(f"CON ex-2008 & ex-2020: n {len(x)} mean net {100*x.n.mean():.3f}% t {x.n.mean()/x.n.std()*np.sqrt(len(x)):.2f} sum {100*x.n.sum():.1f}% (all: {100*t0.n.sum():.1f}% t {t0.n.mean()/t0.n.std()*np.sqrt(len(t0)):.2f})")
# TT when the 3 sigma stop is too wide for the pot
s=pd.Series(3*sd14,index=idx); e=tt0.set_index("ent"); big=e[s.reindex(e.index)>THS]; print(f"TT entries where 3sd stop >{THS:.1%} of price (min stake over 2% of pot at today's ratio): {len(big)} trades, net sum {100*big.n.sum():.1f}%, years {sorted(set(big.index.year))}")
# historical-rate financing: fed funds + 3%
ff=pd.read_csv("/home/claude/qlab-git/data_daily/FEDFUNDS.csv"); print("FEDFUNDS cols",list(ff.columns),ff.iloc[0].tolist(),ff.iloc[-1].tolist())
pickle.dump(keep,open(S+"/keep.pkl","wb"))
