import sys; sys.path.insert(0,"/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker369")
from core import *
pd.set_option("display.width",250); pd.set_option("display.max_columns",30)
d=load(); sl=sleeves(d); c=d.close
ret=c.pct_change().fillna(0); nights=pd.Series(d.index,index=d.index).diff().dt.days.fillna(0)
START="2000-01-03"; END=d.index[-1]
def daily(pos, spread="pts", rate=0.07, gross=False):
    """pos: bool series = held after close t. Daily return on notional for day t = pos[t-1]*ret[t] - costs."""
    p=pos.astype(float); held=p.shift(1).fillna(0); r=held*ret
    if gross: return r
    entry=(p>held)  # entered at close t
    sp=(0.5/c if spread=="pts" else 1e-4 if spread=="bp" else 0.0)*entry   # round-trip spread booked at entry
    fin=held*rate*nights/365.0
    return r-sp-fin
def trades(pos):
    p=pos.values; idx=d.index; out=[]; i=0; n=len(p)
    while i<n:
        if p[i] and (i==0 or not p[i-1]):
            j=i
            while j+1<n and p[j]: j+=1
            if p[j]: j=n-1  # still open at end
            out.append((idx[i],idx[j],c.iloc[i],c.iloc[j],(idx[j]-idx[i]).days)); i=j
            if p[j]: break
        else: i+=1
    t=pd.DataFrame(out,columns=["ent","ex","pe","px","nights"]); t["g"]=t.px/t.pe-1; return t
def tnet(t,spread="pts",rate=0.07):
    sp=0.5/t.pe if spread=="pts" else 1e-4 if spread=="bp" else 0
    return t.g-sp-rate*t.nights/365.0
def stats(rs, tr_list, a, b, label, tn=None):
    """rs: list of daily series to add (each 1x notional); tr_list: trades frames (with net col 'n')"""
    r=sum(rs).loc[a:b]; eq=(1+r).cumprod(); yrs=(pd.Timestamp(b)-pd.Timestamp(a)).days/365.25
    tr=pd.concat(tr_list); tr=tr[(tr.ent>=a)&(tr.ent<=b)]
    yr=r.groupby(r.index.year).apply(lambda x:(1+x).prod()-1)
    return dict(lab=label,trades=len(tr),win=round((tr.n>0).mean()*100,1),mean_pct=round(tr.n.mean()*100,3),total_pct=round((eq.iloc[-1]-1)*100,1),
        ann_pct=round((eq.iloc[-1]**(1/yrs)-1)*100,2),simple_sum_pct=round(r.sum()*100,1),maxdd_pct=round((eq/eq.cummax()-1).min()*100,1),worst_tr=round(tr.n.min()*100,2),
        worst_yr=f"{yr.idxmin()}:{yr.min()*100:.1f}",yrs_pos=f"{(yr>0).sum()}/{len(yr)}")
con=sl.any(axis=1); tt=sl["TT"]; con4=sl[["D7","CRSI","3DHL","R3"]].any(axis=1)
inmkt=lambda p,a,b: round(p.shift(1).fillna(False).loc[a:b].mean()*100,1)
last=END; P=[("2000-2026",START,last),("2000-2009",START,"2009-12-31"),("2010-2019","2010-01-01","2019-12-31"),("2020-2026","2020-01-01",last),
   ("last36m",last-pd.DateOffset(months=36)+pd.Timedelta(days=1),last),("last12m",last-pd.DateOffset(months=12)+pd.Timedelta(days=1),last),
   ("post-pub 2009+","2009-01-01",last),("post-pub 2020+","2020-01-01",last),("last10y",last-pd.DateOffset(years=10)+pd.Timedelta(days=1),last)]
print("DATA",d.index[0],d.index[-1],"test from",START,"bars",len(d.loc[START:]))
def run(spread,rate,gross=False,periods=P,show=True):
    rows=[]
    for nm,pos_list in [("CON",[con]),("TT",[tt]),("CON+TT",[con,tt]),("CON ex-Tue",[con4]),("CONex+TT",[con4,tt])]:
        rs=[daily(p,spread,rate,gross) for p in pos_list]; trl=[]
        for p in pos_list:
            t=trades(p); t["n"]=t.g if gross else tnet(t,spread,rate); trl.append(t)
        for pn,a,b in periods:
            s=stats(rs,trl,a,b,nm); s["period"]=pn; s["inmkt%"]=sum(inmkt(p,a,b) for p in pos_list); rows.append(s)
    return pd.DataFrame(rows).set_index(["lab","period"])
print("\n=== GROSS (no costs, no stop) ==="); G=run(None,0,True); print(G.to_string())
print("\n=== NET base: 0.5pt spread + 7% financing ==="); N=run("pts",0.07); print(N.to_string())
print("\n=== cost sensitivity, full period & decades (ann % and total %) ===")
rows=[]
for sp in ["pts","bp"]:
    for rt in [0.05,0.07,0.09]:
        R=run(sp,rt,periods=P[:4]+P[8:9]); R=R[["ann_pct","mean_pct","yrs_pos"]].copy(); R["spread"]=sp; R["rate"]=rt; rows.append(R.reset_index())
A=pd.concat(rows); print(A.pivot_table(index=["lab","period"],columns=["spread","rate"],values="ann_pct").to_string())
print(A.pivot_table(index=["lab","period"],columns=["spread","rate"],values="mean_pct").to_string())
print("\n=== cost share of gross edge (sum of simple daily returns, % of notional) ===")
for nm,pl in [("CON",[con]),("TT",[tt]),("CON+TT",[con,tt]),("CON ex-Tue",[con4])]:
    for pn,a,b in P[:4]+P[8:9]:
        g=sum(daily(p,None,0,True) for p in pl).loc[a:b].sum(); out=f"{nm:10s} {pn:10s} gross {g*100:7.1f}%"
        for sp in ["pts","bp"]:
            s=sum(daily(p,sp,0.0) for p in pl).loc[a:b].sum(); out+=f" | spread({sp}) {100*(g-s):5.1f}% = {100*(g-s)/g:5.1f}% of gross"
        for rt in [0.05,0.07,0.09]:
            f=sum(daily(p,None,rt) for p in pl).loc[a:b].sum(); out+=f" | fin{int(rt*100)}% {100*(g-f):5.1f}% = {100*(g-f)/g:5.1f}%"
        print(out)
print("\nspread 0.5pt as bp of price by year:", (0.5/c*1e4).groupby(c.index.year).mean().round(2).loc[2000:].to_dict())
print("\n=== calendar years NET base (compounded %, 1x) ===")
Y=pd.DataFrame({nm:sum(daily(p) for p in pl).loc[START:].groupby(lambda x:x.year).apply(lambda x:((1+x).prod()-1)*100) for nm,pl in [("CON",[con]),("TT",[tt]),("CON+TT",[con,tt]),("CONexTue",[con4])]})
Y["SPX"]=ret.loc[START:].groupby(lambda x:x.year).apply(lambda x:((1+x).prod()-1)*100); print(Y.round(1).to_string())
print("\n=== per sleeve standalone (gross / net base), full, pre-2009, 2009+, 2020+ ===")
for k in NAMES:
    t=trades(sl[k]); t["n"]=tnet(t)
    for pn,a,b in [("2000-26",START,last),("2000-08",START,"2008-12-31"),("2009+","2009-01-01",last),("2020+","2020-01-01",last),("last10y",P[8][1],last)]:
        x=t[(t.ent>=a)&(t.ent<=b)]; tt_=x.n.mean()/x.n.std()*np.sqrt(len(x))
        print(f"{k:5s} {pn:8s} n {len(x):4d} win {100*(x.n>0).mean():5.1f}% gross {100*x.g.mean():6.3f}% net {100*x.n.mean():6.3f}% t(net) {tt_:5.2f} sum net {100*x.n.sum():6.1f}% avg nights {x.nights.mean():.1f}")
print("\n=== OVERLAP ===")
for pn,a,b in P[:4]+P[8:9]:
    gC=daily(con,None,0,True).loc[a:b]; h=sl.shift(1).fillna(False).loc[a:b]
    onlyTT=h["TT"]&~h[["D7","CRSI","3DHL","R3"]].any(axis=1); ttd=h["TT"]
    nC=daily(con).loc[a:b].sum(); n4=daily(con4).loc[a:b].sum(); nT=daily(tt).loc[a:b].sum()
    print(f"{pn:10s} CON gross {100*gC.sum():6.1f}% | on TT nights {100*gC[ttd].sum():6.1f}% ({100*gC[ttd].sum()/gC.sum():.0f}%) | on TT-only nights {100*gC[onlyTT].sum():6.1f}% ({100*gC[onlyTT].sum()/gC.sum():.0f}%) | TT nights {ttd.sum()} of which CON already in via other sleeve {int((ttd&~onlyTT).sum())} | NET: CON {100*nC:.1f} CONexTue {100*n4:.1f} TT {100*nT:.1f} -> Tue-sleeve marginal {100*(nC-n4):.1f} ({100*(nC-n4)/nC:.0f}% of CON net)")
rc,rt_=daily(con).loc[START:],daily(tt).loc[START:]; print("daily corr CON vs TT",round(rc.corr(rt_),3)," CONexTue vs TT",round(daily(con4).loc[START:].corr(rt_),3)); 
m=lambda x:x.groupby([x.index.year,x.index.month]).sum(); print("monthly corr CON vs TT",round(m(rc).corr(m(rt_)),3),"CONexTue vs TT",round(m(daily(con4).loc[START:]).corr(m(rt_)),3))
import pickle; pickle.dump(dict(d=d,sl=sl),open(S+"/base.pkl","wb"))
