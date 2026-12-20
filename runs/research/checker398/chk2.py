import pandas as pd, numpy as np
exec(open("chk.py").read().split("# L1")[0].replace("FF=int(sys.argv[1]) if len(sys.argv)>1 else 40","FF=40"))
def rank_ls(sig,k=3):
    w=pd.DataFrame(0.0,index=sig.index,columns=sig.columns)
    for d,row in sig.iterrows():
        s=row.dropna()
        kk=k if len(s)>=8 else 2
        if len(s)<2*kk: continue
        o=s.sort_values(kind="mergesort")
        w.loc[d,o.index[-kk:]]=0.5/kk; w.loc[d,o.index[:kk]]=-0.5/kk
    return w

# missing months
print("months with currency unavailable after first availability:")
for a in A:
    s=ok[a]; s=s[s.idxmax():]; miss=s[~s].index.strftime("%Y-%m").tolist(); print(a,len(miss),miss[:6],miss[-4:])
# raw staleness at month ends
raw=r.copy(); raw["DE"]=raw["DE"].where(raw.index<"1999-01-01",raw["XM"])
for a in A+["US"]:
    s=raw[a].dropna(); me=pd.date_range("1976-01-31","2026-11-30",freq="ME")
    idx=s.index.searchsorted(me,side="right")-1
    gapd=pd.Series((me-s.index[np.clip(idx,0,None)]).days,index=me)[idx>=0]
    print(a,"max stale days",gapd.max(),"at",gapd.idxmax().date(),"n>40:",(gapd>40).sum(), "OUT n>40:",(gapd["2010":]>40).sum())
# fx month-end staleness
for a in A:
    s=fx[a].dropna(); me=pd.date_range("1976-01-31","2026-11-30",freq="ME"); idx=s.index.searchsorted(me,side="right")-1
    g2=(me-s.index[idx]).days; print(a,"fx max stale",g2.max(),end="; ")
print()
# ECB deposit-rate proxy issue: lower XM by 0.5 2014-06..2022-07 (approx depo below MRO)
gap2=gap.copy(); gap2.loc["2014-06":"2022-07","DE"]-=0.004
gap=gap2; ret=(-(lf.diff())+gap.shift(1)/12)["1976-01":]; g_=gap.where(ok)
sgn=np.sign(g_.mean(axis=1)); stats(norm(ok.astype(float)).mul(sgn,axis=0).shift(1),"L1 with EUR depo-rate adj")
stats(rank_ls(g_).shift(1),"L2 with EUR depo-rate adj")
