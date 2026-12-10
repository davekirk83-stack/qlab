import sys; sys.path.insert(0,"/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker369")
from core import *; import pickle
pd.set_option("display.width",250)
B=pickle.load(open(S+"/base.pkl","rb")); d,sl=B["d"],B["sl"]; keep=pickle.load(open(S+"/keep.pkl","rb")); idx=d.index; c=d.close
A20=atr(d,20); sd14=c.pct_change().rolling(14).std(); POT=373.0; PX=c.iloc[-1]
L10=idx[-1]-pd.DateOffset(years=10)+pd.Timedelta(days=1); nights=pd.Series(idx,index=idx).diff().dt.days.fillna(0)
con=sl.any(axis=1); tt=sl["TT"]; con4=sl[["D7","CRSI","3DHL","R3"]].any(axis=1)
def pts(pos,rate=0.07,spread=0.5):
    p=pos.astype(float); held=p.shift(1).fillna(0); return held*c.diff().fillna(0)-spread*(p>held)-held*rate*nights/365*c.shift(1).fillna(0)
def trades_pts(pos,rate=0.07,spread=0.5):
    p=pos.values; out=[]; i=0; n=len(p)
    for i in range(n):
        if p[i] and (i==0 or not p[i-1]):
            j=i
            while j<n-1 and p[j]: j+=1
            out.append((idx[i],c.iloc[j]-c.iloc[i]-spread-rate*(idx[j]-idx[i]).days/365*c.iloc[i], (c.iloc[j]/c.iloc[i]-1)-spread/c.iloc[i]-rate*(idx[j]-idx[i]).days/365))
    return pd.DataFrame(out,columns=["ent","pts","ret"])
print(f"=== MONEY at £0.01/pt, base costs (0.5pt + 7%), no stop, last 10y {L10.date()}..{idx[-1].date()} ===")
print("(a) actual index points of the time (index averaged %.0f); (b) every trade rescaled to today's index level %.0f (return x £%.2f notional)"%(c.loc[L10:].mean(),PX,PX*0.01))
M={}
for nm,pl in [("CON",[con]),("TT",[tt]),("CON+TT",[con,tt]),("CONexTue",[con4])]:
    dp=sum(pts(p) for p in pl).loc[L10:]*0.01; tr=pd.concat([trades_pts(p) for p in pl]); tr=tr[tr.ent>=L10]
    cum=dp.cumsum(); dd=(cum-cum.cummax()).min()
    # rescaled
    pr=sum((p.astype(float).shift(1).fillna(0)*c.pct_change().fillna(0) - 0.5/c*((p.astype(float)>p.astype(float).shift(1).fillna(0))) - p.astype(float).shift(1).fillna(0)*0.07*nights/365) for p in pl).loc[L10:]*PX*0.01
    cr=pr.cumsum(); ddr=(cr-cr.cummax()).min(); M[nm]=pr
    yr=dp.groupby(dp.index.year).sum()
    print(f"{nm:9s} trades {len(tr):4d} | (a) £/trade {0.01*tr.pts.mean():6.3f}  £/yr {dp.sum()/10:6.2f}  worst trade £{0.01*tr.pts.min():6.2f}  worst DD £{dd:6.2f}  total £{dp.sum():.2f} | (b) £/trade {PX*0.01*tr.ret.mean():6.3f}  £/yr {pr.sum()/10:6.2f}  worst trade £{PX*0.01*tr.ret.min():6.2f}  worst DD £{ddr:6.2f} | worst cal yr (a) {yr.idxmin()} £{yr.min():.2f}")
# with runner stops
for nm,k in [("CON 5ATR(re-enter)","CON 5xATR20 (runner: re-enter next close)"),("CON 2ATR(re-enter)","CON 2xATR20 re-enter"),("TT 3sd","TT 3-sigma stop")]:
    r,t=keep[k]; r=r.loc[L10:]*PX*0.01; t=t[t.ent>=L10]; cr=r.cumsum()
    print(f"{nm:20s} (b) trades {len(t)} £/trade {PX*0.01*t.n.mean():.3f} £/yr {r.sum()/10:.2f} worst trade £{PX*0.01*t.n.min():.2f} worst DD £{(cr-cr.cummax()).min():.2f}")
print("\n=== BOOTSTRAP: circular block bootstrap of monthly net £ (rescaled to today's level, £0.01/pt), block 3 months, 2000 resamples ===")
rng=np.random.default_rng(369)
def boot(m,H,B=2000,blk=3):
    v=m.values; n=len(v); out=np.empty(B)
    for b in range(B):
        s=[]; 
        while len(s)<H:
            st=rng.integers(n); s.extend(v[(st+np.arange(blk))%n])
        out[b]=np.sum(s[:H])
    return out
allret={}
for nm,pl in [("CON",[con]),("TT",[tt]),("CON+TT",[con,tt]),("CONexTue",[con4])]:
    full=sum((p.astype(float).shift(1).fillna(0)*c.pct_change().fillna(0) - 0.5/c*((p.astype(float)>p.astype(float).shift(1).fillna(0))) - p.astype(float).shift(1).fillna(0)*0.07*nights/365) for p in pl).loc["2000":]*PX*0.01
    allret[nm]=full
    for lab,x in [("last10y",full.loc[L10:]),("2000-2026",full),("last 5y",full.loc[idx[-1]-pd.DateOffset(years=5):])]:
        m=x.groupby([x.index.year,x.index.month]).sum(); o=f"{nm:9s} sample {lab:9s} months {len(m):3d} mean £{m.mean():.3f}/mo sd £{m.std():.2f} | actual share of months >0: {100*(m>0).mean():.0f}%"
        for H in (3,12):
            bz=boot(m,H); o+=f" | {H:2d}m: P(profit) {100*(bz>0).mean():.1f}%  median £{np.median(bz):.2f}  5th pct £{np.percentile(bz,5):.2f}"
        # empirical rolling windows
        for H in (3,12): rr=m.rolling(H).sum().dropna(); o+=f" | actual rolling {H}m >0: {100*(rr>0).mean():.0f}%"
        print(o)
print("\n=== LIVE STAKE under fit()/size_for at pot £373 (stake = floor(2% pot / stop pts), min 0.01) ===")
a=(A20/c).loc[L10:]; s3=(3*sd14).loc[L10:]
for nm,stopfrac in [("CON 5xATR",5*a),("TT 3sd",s3)]:
    want=0.02*POT/(stopfrac*PX); st=np.maximum(0.01,np.floor(want*100)/100); 
    print(nm,"today stop pts",round(float(stopfrac.iloc[-1]*PX),0),"stake today",float(st.iloc[-1]),"| last-10y distribution of stake at today's pot & price level:",st.round(2).value_counts(normalize=True).sort_index().round(3).to_dict(), "median",st.median(),"notional at median £",round(st.median()*PX,0))
# vol-sized P&L (stake varies as coded), last 10y, rescaled: for each trade stake at entry
def sized(pos,stopfrac,lab,fallback=None):
    t=trades_pts(pos); t=t[t.ent>=L10].copy(); sf=stopfrac.reindex(t.ent).values; want=0.02*POT/(sf*PX); st=np.maximum(0.01,np.floor(want*100)/100)
    over=(0.01*sf*PX>0.02*POT); t["stake"]=st; t["gbp"]=t.ret*PX*st
    print(f"{lab}: trades {len(t)}; mean stake {st.mean():.3f}; £/trade {t.gbp.mean():.3f}; £/yr {t.gbp.sum()/10:.2f}; worst trade £{t.gbp.min():.2f}; trades where min stake breaches 2% (fallback/skip zone): {int(over.sum())}, their £ at 0.01: {t.gbp[over].sum():.2f}; fixed-0.01 total £{(t.ret*PX*0.01).sum():.2f} vs sized £{t.gbp.sum():.2f}")
sized(con,5*A20/c,"CON sized as coded (no stop effect, no skip)"); sized(tt,3*sd14,"TT sized as coded")
print("\n=== CON entries by ATR zone (net base, per trade leg) ===")
t0=keep["CON no stop"][1].copy(); t2=keep["CON 2xATR20 re-enter"][1].copy(); t5=keep["CON 5xATR20 (runner: re-enter next close)"][1].copy()
TH5=0.02*POT/0.05/PX; TH2=0.02*POT/0.02/PX
for nm,t in [("no stop",t0),("5 ATR",t5),("2 ATR",t2)]:
    z=(A20/c).reindex(t.ent).values; t["zone"]=np.where(z<=TH5,"A: ATR<=2.06% (5ATR ok)",np.where(z<=TH2,"B: 2.06-5.14% (2ATR fallback)","C: >5.14% (skip)"))
    g=t.groupby("zone").agg(n=("n","size"),mean_pct=("n",lambda x:round(100*x.mean(),3)),sum_pct=("n",lambda x:round(100*x.sum(),1)),stops=("why",lambda x:int((x=="stop").sum())),worst=("n",lambda x:round(100*x.min(),2)))
    print(nm); print(g.to_string())
    g2=t[t.ent>=L10].groupby("zone").agg(n=("n","size"),sum_pct=("n",lambda x:round(100*x.sum(),1)),stops=("why",lambda x:int((x=="stop").sum()))); print(" last10y:",g2.to_dict("index"))
print("\n=== financing at historical rates (fed funds monthly avg + 3.0% admin), 0.5pt spread ===")
ff=pd.read_csv("/home/claude/qlab-git/data_daily/FEDFUNDS.csv",comment="#",names=["month","rate","x"],skiprows=2)[["month","rate"]]; ff=ff[ff.month.astype(str).str.match(r"\d{4}-\d{2}")]; ff["rate"]=ff.rate.astype(float); ff=ff.set_index("month").rate.sort_index()
rt=pd.Series(idx.strftime("%Y-%m"),index=idx).map(ff).ffill().bfill()/100+0.03; print("rate used: by year avg",rt.groupby(idx.year).mean().round(3).loc[2000:].to_dict())
for nm,pl in [("CON",[con]),("TT",[tt]),("CON+TT",[con,tt]),("CONexTue",[con4])]:
    r=sum((p.astype(float).shift(1).fillna(0)*c.pct_change().fillna(0) - 0.5/c*((p.astype(float)>p.astype(float).shift(1).fillna(0))) - p.astype(float).shift(1).fillna(0)*rt*nights/365) for p in pl)
    o=f"{nm:9s}"
    for pn,a,b in [("2000-26","2000-01-03",None),("2000-09","2000-01-03","2009-12-31"),("2010-19","2010-01-01","2019-12-31"),("2020-26","2020-01-01",None),("last10y",L10,None),("last36m",idx[-1]-pd.DateOffset(months=36),None),("last12m",idx[-1]-pd.DateOffset(months=12),None)]:
        x=r.loc[a:b]; yrs=(x.index[-1]-x.index[0]).days/365.25; o+=f" | {pn} ann {100*((1+x).prod()**(1/yrs)-1):5.2f}%"
    y=r.loc["2000":].groupby(lambda x:x.year).apply(lambda x:(1+x).prod()-1); o+=f" | yrs+ {(y>0).sum()}/{len(y)} neg: {[int(k) for k in y[y<=0].index]}"
    print(o)
print("\n=== dividends: S&P 500 yield credited to longs by IG on days held (not in price index). approx 1.3%/yr now, ~1.9% avg 2000-26 x share of time held ===")
for nm,p in [("CON",con),("TT",tt),("CONexTue",con4)]: print(nm,"time in market",round(100*p.loc['2000':].mean(),1),"% -> dividend credit approx",round(p.loc['2000':].mean()*1.9,2),"%/yr of notional 2000-26 avg;",round(p.loc[L10:].mean()*1.4,2),"%/yr at ~1.4% (last 10y)")
