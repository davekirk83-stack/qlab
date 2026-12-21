import warnings; warnings.filterwarnings("ignore")
from base import *
from scipy import stats
print("\nWALCL obs weekdays", pd.Series(fred("WALCL").index.dayofweek).value_counts().to_dict(), "WTREGEN", pd.Series(fred("WTREGEN").index.dayofweek).value_counts().to_dict())
H2=("2024-07-01","2026-12-31"); W5=("2022-01-01","2026-12-31")
def nonover(S,f,a,b,L=20,drop=False):
    res=[]
    for off in range(L):
        s=S.loc[a:b].iloc[off::L]; ff=f.reindex(s.index); m=ff.notna(); s=s[m]; ff=ff[m]; bu=ff[s>0]; be=ff[s<0]
        if drop and len(bu)>1: bu=bu.drop(bu.idxmax())
        if len(bu)>1 and len(be)>1: res.append((len(bu),len(be),bu.mean(),be.mean(),stats.ttest_ind(bu,be,equal_var=False).statistic,(bu>0).mean(),(be>0).mean()))
    r=np.array(res); return f"non-overlap avg over {len(r)} offsets: nbull {r[:,0].mean():.1f} nbear {r[:,1].mean():.1f} bull {100*r[:,2].mean():+.2f}% bear {100*r[:,3].mean():+.2f}% Welch t mean {r[:,4].mean():+.2f} (range {r[:,4].min():+.2f}..{r[:,4].max():+.2f}) up {100*r[:,5].mean():.0f}%/{100*r[:,6].mean():.0f}%"
def dropmonth(S,f,a,b,L=20):
    s=S.loc[a:b]; ff=f.reindex(s.index); ym=s.index.to_period("M"); contrib=(ff*(s>0)).groupby(ym).sum(); worst=contrib.idxmax(); keep=ym!=worst; s2=s[keep]; f2=ff[keep]
    bb,t=nwt(s2,f2,L); return f"drop best bullish month {worst}: t {t:+.2f} bull {100*f2[s2>0].mean():+.2f}% bear {100*f2[s2<0].mean():+.2f}%"
S5=V[["mom12","breadth_rev","curve_rev","netliq"]].sum(1)
print("\n== ITEM 2: second half Jul24-26 ==")
for nm,S in (("best4",S5),("netliq",V.netliq)):
    desc(S,fs,*H2,20,nm+" H2 daily"); print("  ",nonover(S,fs,*H2)); print("   drop-best-sample:",nonover(S,fs,*H2,drop=True)); print("  ",dropmonth(S,fs,*H2))
    s=S.loc[H2[0]:H2[1]]; ff=fs.reindex(s.index); print("   bull fwd by quarter:", (100*ff[s>0].groupby(s[s>0].index.to_period('Q')).agg(['count','mean'])).round(1).to_dict('index'))
print("\n lookback / publication lag grid (netliq alone, and best4 with that netliq):")
for lag in (0,2):
    for lb in (45,65,90):
        v,nl=netliq(lb,lag); S=V[["mom12","breadth_rev","curve_rev"]].sum(1)+v
        for a,b,tag in ((*W5,"22-26"),(*H2,"H2"),("2022-01-01","2024-06-30","H1")):
            desc(v,fs,a,b,20,f" NL lb{lb} lag{lag} {tag}"); desc(S,fs,a,b,20,f" B4 lb{lb} lag{lag} {tag}")
v0,_=netliq(65,0); v2,_=netliq(65,2); print(" days vote differs with 2bd lag 2022-26:", (v0!=v2).loc["2022":"2026"].mean())
print("\n netliq other eras:")
for a,b in (("2003","2008"),("2009","2012"),("2013","2021"),("2013","2016"),("2017","2019"),("2020","2021"),("2022","2023"),("2024","2026"),("2006","2021")):
    desc(v0,fs,a,b,20,f" NL65 {a}-{b}"); 
for y in range(2022,2027): desc(v0,fs,str(y),str(y),20,f" NL65 {y}")
print("\n== ITEM 3: curve ==")
cvr=fred("T10Y2Y")
def episodes(mask,gap):
    idx=mask.index[mask.values]; 
    if len(idx)==0: return []
    ep=[[idx[0],idx[0]]]
    for d in idx[1:]:
        if (d-ep[-1][1]).days>gap: ep.append([d,d])
        else: ep[-1][1]=d
    return ep
for a,b in (("2006","2026"),("2022","2026"),("2006","2015"),("2016","2026")):
    x=cvr.loc[a:b]; ep=episodes(x<0,30); print(f" {a}-{b}: inverted {100*(x<0).mean():.0f}% of days; episodes(gap>30d): ",[(e[0].date().isoformat(),e[1].date().isoformat(),int((x.loc[e[0]:e[1]]<0).sum())) for e in ep])
for a,b in (("2006","2026"),("2006","2015"),("2016","2026"),("2022","2026"),("2022-01-01","2024-06-30"),("2024-07-01","2026"),("2000","2005"),("2006","2008"),("2019","2020"),("2022","2022"),("2023","2023"),("2024","2024")):
    desc(V.curve_rev,fs,a,b,20,f" curve_rev {a}-{b}")
print(" S&P during inversion Jul22-Aug24:", c.loc["2024-08-30"]/c.loc["2022-07-06"]-1, " always-hold mean 20d fwd 22-26:", fs.loc["2022":"2026"].mean())
# best4 without curve / replaced
desc(V[["mom12","breadth_rev","netliq"]].sum(1),fs,*W5,20," best4 minus curve 22-26"); desc(V[["mom12","breadth_rev","netliq"]].sum(1),fs,*H2,20," best4 minus curve H2")
print("\n== ITEM 4: BTC ==")
SB=B[["rsi14_rev","funding","ndx_trend","vix_rev"]].sum(1)
for a,b in (("2017","2026"),("2022","2026"),("2018","2019"),("2022","2023"),("2024","2026")):
    (g,dd),(gh,ddh),inv=follow(SB,bc,a,b,365); print(f" follow {a}-{b}: {100*g:+.1f}%/yr dd {100*dd:.0f}% in {100*inv:.0f}% v hold {100*gh:+.1f}%/yr dd {100*ddh:.0f}%")
for sh in (0,1):
    Bf=B.copy(); x=f7same.shift(sh); Bf["funding"]=tri(x<0,x>0.0003).where(x.notna(),0); S=Bf[["rsi14_rev","funding","ndx_trend","vix_rev"]].sum(1); (g,dd),(gh,ddh),inv=follow(S,bc,"2017","2026",365); print(f"  funding shift {sh}: follow {100*g:+.1f}%/yr dd {100*dd:.0f}%")
for cost in (0,0.001,0.003): print("  cost",cost,[round(100*z,1) for z in follow(SB,bc,"2017","2026",365,cost)[0]], [round(100*z,1) for z in follow(SB,bc,"2022","2026",365,cost)[0]])
for a,b in (("2017","2026"),("2022","2026")):
    s=SB.loc[a:b]; print(f" bullish episodes {a}-{b}: raw runs {len(episodes(s>0,1))}, merged gap<=7d {len(episodes(s>0,7))}, merged gap<=28d {len(episodes(s>0,28))}; switches/yr {(s>0).astype(int).diff().abs().sum()/((s.index[-1]-s.index[0]).days/365):.0f}")
excl=SB[~SB.index.year.isin([2017,2020,2021])]; fx=fb.reindex(excl.index); bb,t=nwt(excl,fx,28); print(f" drop 2017,2020,2021: t {t:+.2f} bull {100*(excl>0).mean():.0f}% -> {100*fx[excl>0].mean():+.1f}% (up {100*(fx[excl>0]>0).mean():.0f}%) bear {100*(excl<0).mean():.0f}% -> {100*fx[excl<0].mean():+.1f}% neut {100*fx[excl==0].mean():+.1f}% | all {100*fx.mean():+.1f}%")
for a,b in (("2017","2017"),("2018","2019"),("2020","2021"),("2022","2023"),("2024","2026"),("2017","2019")):
    desc(SB,fb,a,b,28,f" best4 {a}-{b}")
print(" RSI14>70 by era (days, mean fwd28 v all days in era):")
for a,b in (("2017","2019"),("2018","2019"),("2020","2021"),("2022","2023"),("2024","2026")):
    m=(r14>70).loc[a:b]; ff=fb.loc[a:b]; ep=episodes(m,14); bb,t=nwt(m.astype(float),ff,28); print(f"  {a}-{b}: {m.sum()} days in {len(ep)} episodes; fwd {100*ff[m].mean():+.1f}% (up {100*(ff[m]>0).mean():.0f}%) v rest {100*ff[~m].mean():+.1f}% (up {100*(ff[~m]>0).mean():.0f}%) t {t:+.2f}")
print(" funding increment:")
for cols in (["rsi14_rev","ndx_trend"],["rsi14_rev","ndx_trend","funding"],["rsi14_rev","ndx_trend","vix_rev"],["rsi14_rev","ndx_trend","vix_rev","funding"],["funding"]):
    S=B[cols].sum(1)
    for a,b in (("2017","2026"),("2020","2026"),("2022","2026")):
        t=desc(S,fb,a,b,28,f"  {'+'.join(cols)} {a}-{b}"); (g,dd),_,inv=follow(S,bc,a,b,365); print(f"      follow {100*g:+.1f}%/yr dd {100*dd:.0f}%")
print(" funding vote freq 2020-26:", B.funding.loc["2020":"2026"].value_counts(normalize=True).round(3).to_dict(), " days best4 state changes if funding removed:", ((np.sign(SB)!=np.sign(SB-B.funding)).loc["2020":"2026"]).mean())
