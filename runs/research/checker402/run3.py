import sys; sys.path.insert(0,'/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker402')
from core import *
D='/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker402/'
def stats(t,lab,nm,a="2000",z="2026-12-31",extra=0.0):
    t=t[(t.entry>=a)&(t.entry<=z)]
    if len(t)==0: print(lab,"none"); return
    yrs=(min(pd.Timestamp(z),pd.Timestamp("2026-12-03"))-max(pd.Timestamp(a),pd.Timestamp("2000-01-03"))).days/365.25
    net=t.net-extra
    # book daily series: avg across nm markets on exit date
    s=(net.groupby(t.exit).sum()/nm).sort_index()
    eq=(1+s).cumprod(); dd=(eq/eq.cummax()-1).min()
    ann=eq.iloc[-1]**(1/yrs)-1
    bd=net.groupby(t.entry).mean(); tcl=bd.mean()/bd.std()*np.sqrt(len(bd))
    print(f"{lab:34s} tr/yr/mkt {len(t)/yrs/nm:5.1f}  bp {net.mean()*1e4:6.1f}  %/yr {ann*100:5.2f}  maxDD {dd*100:6.1f}  ret/DD {ann/abs(dd):5.2f}  win {100*(net>0).mean():4.1f}%  t_dateclust {tcl:5.2f} (dates {len(bd)})")
for b in sys.argv[1:]:
    t=pd.read_pickle(D+b+".pkl")
    for name,sub,nm in [("SPX",t[t.mkt=="SPX"],1),("NDX",t[t.mkt=="NDX"],1),("POOL16",t,16),("nonUS12",t[~t.mkt.isin(["SPX","NDX","DJI","RUT"])],12)]:
        for fl,f in [("all",sub),("ma<200",sub[sub.ma==0]),("ma>200",sub[sub.ma==1]),("KEY DOWN",sub[sub.key==-1]),("KEY UP",sub[sub.key==1])]:
            print(f"--- {b} {name} {fl}")
            stats(f,"  full",nm)
            if fl in("ma<200","KEY DOWN","all"):
                for n,a,z in [("2000-09","2000","2009-12-31"),("2010-17","2010","2017-12-31"),("2018-26","2018","2026-12-31"),("2023-26","2023","2026-12-31")]: stats(f,"  "+n,nm,a,z)
                stats(f,"  full @6bp",nm,extra=3e-4)
                yr=f.entry.dt.year; stats(f[~yr.isin([2008,2009,2020])],"  ex 08-09,20 (yrs not adj)",nm)
