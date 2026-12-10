import sys; sys.path.insert(0,"/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/checker369")
from core import *; import pickle
pd.set_option("display.width",250)
B=pickle.load(open(S+"/base.pkl","rb")); d,sl=B["d"],B["sl"]; idx=d.index
m=pd.read_csv("/home/claude/qlab-git/data_alpaca/SPY_1m.csv.gz"); m["ts"]=pd.to_datetime(m.ts,utc=True).dt.tz_convert("America/New_York"); m=m.set_index("ts")
m["date"]=m.index.normalize().tz_localize(None); m["hm"]=m.index.hour*60+m.index.minute
reg=m[(m.hm>=570)&(m.hm<960)]; pre=m[(m.hm>=240)&(m.hm<940)]; r1540=reg[reg.hm<940]
g=pd.DataFrame({"cl":reg.groupby("date").close.last(),"last_hm":reg.groupby("date").hm.last(),"p1540":r1540.groupby("date").close.last(),"h1540":r1540.groupby("date").high.max(),"l1540":r1540.groupby("date").low.min(),
   "hday":reg.groupby("date").high.max(),"lday":reg.groupby("date").low.min(),"hext":pre.groupby("date").high.max(),"lext":pre.groupby("date").low.min(),"n":reg.groupby("date").size()})
g=g[g.index.isin(idx)]; print("SPY 1m days",len(g),g.index[0].date(),g.index[-1].date(),"half days (last regular bar before 15:00):",int((g.last_hm<900).sum()),"thin days n<300:",int((g.n<300).sum()))
g=g[(g.last_hm>=955)&(g.n>=300)]
# sanity: SPY close-to-close vs SPX
x=(g.cl.pct_change()-d.close.reindex(g.index).pct_change()).dropna(); print("SPY reg close ret minus SPX ret: sd bp",round(x.std()*1e4,1),"max abs bp",round(x.abs().max()*1e4,1), "(ex-div days / auction diff)")
q=(g.p1540/g.cl); print("15:40->close move: sd %.3f%%, mean abs %.3f%%, 95th pct abs %.3f%%, max abs %.2f%%"%(100*(1/q-1).std(),100*(1/q-1).abs().mean(),100*(1/q-1).abs().quantile(.95),100*(1/q-1).abs().max()))
c=d.close; h=d.high; l=d.low
cp=(c.reindex(g.index)*q); hp=h.reindex(g.index)*(g.h1540/g.hday); lp=l.reindex(g.index)*(g.l1540/g.lday)
hx=h.reindex(g.index)*(g.hext/g.hday); lx=l.reindex(g.index)*(g.lext/g.lday)   # 04:00-15:40 ET range (proxy for IG's all-session day high/low)
# final-data helpers
x_=c.diff(); upf=x_.clip(lower=0).ewm(alpha=.5,adjust=False).mean(); dnf=(-x_.clip(upper=0)).ewm(alpha=.5,adjust=False).mean(); r2f=rsi(c)
E,X=signals(d); fin={k:pd.Series(state(E[k],X[k]),index=idx) for k in NAMES}
def prov(hi,lo):
    rows=[]
    for t in g.index:
        i=idx.get_loc(t); cc=cp[t]; cl_=c.values[i-199:i]; c1=c.values[i-1]
        ma200=(cl_.sum()+cc)/200; ma5=(c.values[i-4:i].sum()+cc)/5; up=cc>ma200
        dx=cc-c1; u=upf.values[i-1]*.5+max(dx,0)*.5; dn=dnf.values[i-1]*.5+max(-dx,0)*.5; r2=100-100/(1+u/dn) if dn>0 else np.nan
        r1,r0=r2f.values[i-1],r2f.values[i-2]; w=np.r_[c.values[i-6:i],cc]
        H=np.r_[h.values[i-3:i],hi[t]]; L=np.r_[l.values[i-3:i],lo[t]]; lhll=(H[3]<H[2]<H[1]<H[0]) and (L[3]<L[2]<L[1]<L[0])
        e={"D7":up and cc==w.min(),"CRSI":up and (r2+r1<35),"3DHL":up and cc<ma5 and lhll,"R3":up and r2<r1 and r1<r0 and r0<60 and r2<10,"TT":t.dayofweek==0 and cc<c1}
        x={"D7":cc==w.max(),"CRSI":r2>65,"3DHL":cc>ma5,"R3":r2>70,"TT":True}
        st={}
        for k in NAMES:
            was=fin[k].values[i-1]; st[k]=(not x[k]) if was else bool(e[k])
        rows.append(st)
    return pd.DataFrame(rows,index=g.index)
for lab,(hi,lo) in {"A: today's high/low = cash session to 15:40":(hp,lp),"B: today's high/low = 04:00-15:40 ET incl. pre-market (proxy for IG's own day range)":(hx,lx)}.items():
    P=prov(hi,lo); F=pd.DataFrame({k:fin[k].reindex(g.index) for k in NAMES})
    print("\n###",lab)
    for k in NAMES:
        a,b=P[k],F[k]; print(f" sleeve {k:5s}: days in trade final {int(b.sum()):4d} live {int(a.sum()):4d}; state differs on {int((a!=b).sum()):3d} days ({100*(a!=b).mean():.2f}%); live-on/final-off {int((a&~b).sum())}, live-off/final-on {int((~a&b).sum())}")
    pl=P.any(axis=1); pf=F.any(axis=1); print(f" CON position: differs on {int((pl!=pf).sum())} of {len(g)} days ({100*(pl!=pf).mean():.2f}%); live long/backtest flat {int((pl&~pf).sum())}, live flat/backtest long {int((~pl&pf).sum())}")
    # returns: consecutive days in g only
    nxt_ok=pd.Series(g.index,index=g.index).shift(-1)==pd.Series(idx,index=idx).shift(-1).reindex(g.index)
    r_cc=(c.shift(-1)/c-1).reindex(g.index); r_live=(cp.shift(-1)/cp-1)
    ok=nxt_ok&r_live.notna()
    def tr(p): return int(((p.astype(int).diff()==1)&ok).sum())
    yrs=(g.index[-1]-g.index[0]).days/365.25
    for nm,a,b in [("CON",pl,pf),("TT",P["TT"],F["TT"])]:
        print(f" {nm}: backtest close-to-close gross sum {100*(r_cc[ok]*b[ok]).sum():.1f}% ({tr(b)} entries) | live process 15:40-to-15:40 with provisional signals {100*(r_live[ok]*a[ok]).sum():.1f}% ({tr(a)} entries) | final signals but traded 15:40-15:40 {100*(r_live[ok]*b[ok]).sum():.1f}%  [{yrs:.1f} yrs]")
    mon=g.index[g.index.dayofweek==0]; a=P["TT"].reindex(mon); b=(c.reindex(mon)<c.shift(1).reindex(mon)); a_e=(cp.reindex(mon)<c.shift(1).reindex(mon))
    print(f" Mondays {len(mon)}: down at 15:40 {int(a_e.sum())}, down at close {int(b.sum())}; signal flipped between 15:40 and the close on {int((a_e!=b).sum())} Mondays ({100*(a_e!=b).mean():.1f}%): bought but closed up {int((a_e&~b).sum())}, not bought but closed down {int((~a_e&b).sum())}")
    fl=mon[(a_e!=b).values]; print("   Tuesday close-to-close return after flipped Mondays: bought-in-error mean %.3f%%, missed mean %.3f%%"%(100*r_live.reindex(mon)[(a_e&~b).values].mean(),100*r_cc.reindex(mon)[(~a_e&b).values].mean()))
    if lab.startswith("A"):
        yy=pd.DataFrame({"bt":(r_cc*F["TT"])[ok],"live":(r_live*P["TT"])[ok],"conbt":(r_cc*pf)[ok],"conlive":(r_live*pl)[ok]}); print((100*yy.groupby(yy.index.year).sum()).round(1).T.to_string())
# 24h low vs cash low (stop exposure outside cash hours), IG-cache 5m Nov 2025-Dec 2026
f=pd.read_csv("/home/claude/qlab-git/data_ig_cache/USA500IDXUSD_5m.csv"); f["ts"]=pd.to_datetime(f.ts,utc=True).dt.tz_convert("America/New_York"); f=f.set_index("ts"); hm=f.index.hour*60+f.index.minute
# 'night' = from 16:00 ET close to next 09:30 open ; measure min low over the close->next close window vs min(cash low next day)
f["sess"]=(f.index+pd.Timedelta(hours=8)).normalize().tz_localize(None)   # 16:00 ET rolls into the next session date
f=f[f.sess.dt.dayofweek<5]; allow=f.groupby("sess").low.min(); cash=f[(hm[f.index.get_indexer(f.index)]>=570)&(hm[f.index.get_indexer(f.index)]<960)] if False else f[((f.index.hour*60+f.index.minute)>=570)&((f.index.hour*60+f.index.minute)<960)]
cl=cash.groupby("sess").low.min(); j=pd.concat([allow,cl],axis=1,keys=["all","cash"]).dropna(); gap=(j.cash-j["all"])/j.cash
print(f"\n24h vs cash-session low, {len(j)} sessions {j.index[0].date()}..{j.index[-1].date()}: 24h low below cash low on {100*(gap>0.0005).mean():.0f}% of sessions; mean extra depth {100*gap.mean():.2f}%, 95th pct {100*gap.quantile(.95):.2f}%, max {100*gap.max():.2f}%; spread column median {f.spread.median():.2f} pts, median during 15:35-15:45 ET {f[((f.index.hour*60+f.index.minute)>=935)&((f.index.hour*60+f.index.minute)<945)].spread.median():.2f}")
