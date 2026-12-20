import pandas as pd, numpy as np
D="/home/claude/qlab/data_fxmacro/"
A="AU CA CH DE GB JP NO NZ SE".split()
c=pd.read_csv(D+"BIS_WS_CBPOL.csv.gz"); j=c[(c.FREQ=="D")&(c.REF_AREA=="JP")]; t=pd.to_datetime(j.TIME_PERIOD)
d=t.diff().dt.days; big=d[d>40]
print("JP policy gaps>40d:"); 
for i in big.index: print(" ",j.TIME_PERIOD[i-1] if (i-1) in j.index else "?", "->", j.TIME_PERIOD[i], j.OBS_VALUE[i])
x=pd.read_csv(D+"BIS_WS_XRU.csv.gz"); x=x[(x.FREQ=="D")&(x.COLLECTION=="A")&x.REF_AREA.isin(A)]
x["v"]=pd.to_numeric(x.OBS_VALUE,errors="coerce")
fx=x.pivot(index="TIME_PERIOD",columns="REF_AREA",values="v"); fx.index=pd.to_datetime(fx.index); fx=fx.sort_index()["1975-12-01":]
print("last data day",fx.dropna(how="all").index[-1].day_name(),fx.dropna(how="all").index[-1].date())
l=np.log(fx.ffill(limit=5))
def run(incl_partial, since="1976-01-01"):
    w=l.resample("W-FRI").last()
    if not incl_partial: w=w[w.index<=fx.dropna(how="all").index[-1]]
    dx=w.diff().mean(axis=1).dropna()   # + = dollar up (eq-weight log)
    dx=dx[since:]; idx=dx.cumsum(); up=(dx>0).values
    runlen=np.zeros(len(dx),int)
    for i in range(len(dx)): runlen[i]=(runlen[i-1]+1 if i else 1) if up[i] else 0
    return dx,idx,runlen
def fwd(idx,h): return (idx.shift(-h)-idx)
for part in (True,False):
    dx,idx,rl=run(part)
    print("\n== include partial last week:",part,"| last week label",dx.index[-1].date(),"runlen now",rl[-1], "last 9 weekly chg %",np.round(dx.values[-9:]*100,2))
    for N in (5,6,7,8):
        ev=dx.index[rl==N]
        for h in (4,13):
            f=fwd(idx,h); a=f[ev].dropna()*100; base=f.dropna()*100
            def line(a,lab):
                if len(a)<2: return f"{lab} n={len(a)}"
                return f"{lab} n={len(a)} mean{a.mean():+.2f} med{a.median():+.2f} up{(a>0).sum()}/{len(a)} t{a.mean()/a.std(ddof=1)*np.sqrt(len(a)):+.2f}"
            print(f"N={N} h={h} events={len(ev)} |",line(a,"all"),"|",line(a[:"1999"],"76-99"),"|",line(a["2000":],"00-26"),f"| base {base.mean():+.2f} up{(base>0).mean()*100:.0f}%")
    ev=dx.index[rl==7]; f=fwd(idx,4)*100
    print("7-run events & 4w fwd:",[(d.strftime("%Y-%m-%d"),None if np.isnan(f[d]) else round(f[d],2)) for d in ev])
    # trade: short dollar 4w; pnl = -f - 0.03 - 1%*4/52 ; carry ignored (state)
    a=f[ev].dropna(); pnl=-a-0.03-100*0.01*4/52
    print("short USD 4w net: all mean %+.2f sum %+.1f n=%d t=%.2f | since 2000 mean %+.2f sum %+.1f n=%d wins %d"%(pnl.mean(),pnl.sum(),len(pnl),pnl.mean()/pnl.std(ddof=1)*np.sqrt(len(pnl)),pnl["2000":].mean(),pnl["2000":].sum(),len(pnl["2000":]),(pnl["2000":]>0).sum()))
    # >=7 (all weeks in run of 7+), overlapping
    ev2=dx.index[rl>=7]; a2=f[ev2].dropna(); print(">=7 overlapping weeks n=%d mean %+.2f up %d"%(len(a2),a2.mean(),(a2>0).sum()))
    # min gap between events
    print("min weeks between 7-run events:",min(np.diff(np.where(rl==7)[0])))
    # leave-one-out / drop best two
    s=a.sort_values(); print("drop 2 biggest falls -> mean %+.2f ; 1985 event(s):"%s.iloc[2:].mean(), [(d.strftime('%Y-%m-%d'),round(v,2)) for d,v in s.iloc[:3].items()])
