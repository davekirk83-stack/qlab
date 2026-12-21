from eng import *
D=load("AUDCAD")
sp=(D["ac"]-D["bc"])/PIP; nyh=(D["ny"]%1440)//60; nym=D["ny"]%1440
print("scale check: price min/max",D["bc"].min(),D["bc"].max())
print("dukas spread pips: median %.2f mean %.2f p90 %.2f p99 %.2f; share<=1.5: %.2f"%(np.median(sp),sp.mean(),np.percentile(sp,90),np.percentile(sp,99),(sp<=1.5).mean()))
print("median spread by NY hour:",{int(h):round(float(np.median(sp[nyh==h])),2) for h in range(24)})
roll=(nym>=16*60+55)&(nym<18*60+5); print("rollover window median %.1f p90 %.1f max %.0f"%(np.median(sp[roll]),np.percentile(sp[roll],90),sp[roll].max()))
yr=(D["utc"].astype("datetime64[m]").astype("datetime64[Y]").astype(int)+1970)
print("median spread by year:",{int(y):round(float(np.median(sp[yr==y])),2) for y in range(2012,2027)})
# data coverage: minutes per NY trading day, missing weekdays
day=pd.to_datetime(D["utc"].astype("datetime64[m]")).normalize(); c=pd.Series(1,index=day).groupby(level=0).sum()
bd=pd.bdate_range("2012-01-02","2026-12-18"); miss=[d for d in bd if d not in c.index]; thin=c[(c<600)&(c.index.dayofweek<5)]
print("weekdays with no data:",len(miss),[str(d.date()) for d in miss][:40]); print("weekdays with <600 min:",len(thin),"last ts",D["utc"][-1].astype("datetime64[m]"))
gaps=np.diff(D["utc"]); print("gaps >60min not weekend-sized (<2000):",int(((gaps>60)&(gaps<2000)).sum()),"; minute rows/yr",{int(y):int((yr==y).sum()) for y in (2012,2019,2026)})
t=sim(D,mode="1m"); u=D["utc"]
ie=np.searchsorted(u,t.tin.values.astype("datetime64[m]").astype(np.int64)); ix=np.searchsorted(u,t.tout.values.astype("datetime64[m]").astype(np.int64))
t["spin"]=sp[ie]; t["spout"]=sp[ix]; t["gap"]=u[ix]-u[ix-1]; t["tgv"]=0.0
print("dukas spread at entry minute: mean %.2f median %.2f; by NY hour:"%(t.spin.mean(),t.spin.median()),t.groupby("nyh").spin.median().round(2).to_dict())
print("dukas spread at exit minute: mean %.2f median %.2f; at stops mean %.2f"%(t.spout.mean(),t.spout.median(),t[t.why=="stop"].spout.mean()))
# target fills: how many better than limit (fill at open)
mid_o=(D["bo"]+D["ao"])/2; half=0.75*PIP
tg=t[t.why=="tgt"]; xo=np.where(tg.d>0,mid_o[ix[t.why=="tgt"]]-half,mid_o[ix[t.why=="tgt"]]+half)
better=np.abs(tg.ex.values-xo)<1e-12
# gap = minutes since previous data row at exit
print("target exits filled at minute open (gap through limit): %d of %d; of those after a >30min data gap: %d"%(better.sum(),len(tg),int((better&(tg.gap.values>30)).sum())))
# the open-fills right at a new bar (limit level moved): pnl contribution vs filling exactly at the limit is zero diff by construction; quantify value of 'better than limit'
st=t[t.why=="stop"]; so=np.where(st.d>0,mid_o[ix[t.why=="stop"]]-half,mid_o[ix[t.why=="stop"]]+half); worse=np.abs(st.ex.values-so)<1e-12
print("stops filled at open (gapped): %d of %d, after >30min gap (weekend/holiday): %d; r of gapped stops sum %.2f mean %.3f vs non-gapped mean %.3f"%(worse.sum(),len(st),int((worse&(st.gap.values>30)).sum()),st.r.values[worse].sum(),st.r.values[worse].mean(),st.r.values[~worse].mean()))
wk=(t.tout.dt.isocalendar().week.values!=t.tin.dt.isocalendar().week.values); print("spans weekend: n=%d sum %+.1f | within week: n=%d sum %+.1f"%(wk.sum(),t.r[wk].sum(),(~wk).sum(),t.r[~wk].sum()))
print("split 2012-19 %+.1f (n=%d) | 2020-26 %+.1f (n=%d)"%(t.r[t.tin.dt.year<=2019].sum(),(t.tin.dt.year<=2019).sum(),t.r[t.tin.dt.year>=2020].sum(),(t.tin.dt.year>=2020).sum()))
print("holding bars: median",t.bars.median(),"mean",round(t.bars.mean(),2),"; exits on entry bar:",int((t.bars==1).sum()),"sum %+.1f"%t.r[t.bars==1].sum())
r=np.sort(t.r.values); print("drop top 10/20/50:",[round(r[:-k].sum(),1) for k in (10,20,50)])
# bootstrap by month
mo=t.groupby(t.tin.dt.to_period("M")).r.sum().reindex(pd.period_range("2012-01","2026-12",freq="M"),fill_value=0).values
rng=np.random.default_rng(1); bs=rng.choice(mo,(20000,len(mo))).sum(1); print("monthly bootstrap P(total<=0)=%.4f, 5-95%%: %.1f..%.1f"%((bs<=0).mean(),np.percentile(bs,5),np.percentile(bs,95)))
