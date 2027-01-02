import sys, io, contextlib, numpy as np, pandas as pd
sys.argv=["x"]
with contextlib.redirect_stdout(io.StringIO()):
    src=open("src/research/connors_stack.py").read(); exec(src[:src.index("res = {}")])
sys.path.insert(0,"runs/research/mdd")
def inpos(d,e,x):
    c=d.close; t=trades(c,e.fillna(False),x); s=pd.Series(False,index=d.index)
    for _,w in t.iterrows():
        i=c.index.get_loc(w.t0); j=c.index.get_loc(w.t1); s.iloc[i+1:j+1]=True
    return s
def mdd_sig(d,ma200=True):
    c=d.close; e=((c<c.shift(1)).astype(int).rolling(5).sum()>=4)&(c<c.rolling(5).mean())
    if ma200: e=e&(c>c.rolling(200).mean())
    xv=(c>c.rolling(5).mean()).values
    return e,(lambda i,j: bool(xv[j]))
def st(pos,d,a,b):
    r=d.close.pct_change().fillna(0); ent=(pos&~pos.shift(1,fill_value=False)); ret=(r*pos - 0.00019*pos - 0.0001*ent)[a:b]; e=(1+ret).cumprod(); y=ret.groupby(ret.index.year).sum()
    return f"days held {pos[a:b].mean():.0%} trades/yr {ent[a:b].sum()/(len(ret)/252):.0f} annual {ret.mean()*252*100:+5.2f}% Sharpe {ret.mean()/ret.std()*np.sqrt(252):.2f} worst year {y.min()*100:+.1f}% max fall {(e/e.cummax()-1).min()*100:.1f}%"
for f in ("SPX","NDX"):
    d=load(f); S={k:v for k,v in strategies(d).items() if not k.startswith("IBS")}
    u5=pd.Series(False,index=d.index)
    for k,(e,x) in S.items(): u5=u5|inpos(d,e,x)
    m=inpos(d,*mdd_sig(d)); m2=inpos(d,*mdd_sig(d,False))
    for a,b in (("2000","2026"),("2009","2026"),("2019","2026")):
        print(f"{f} {a}-{b}: CON five     {st(u5,d,a,b)}"); print(f"{f} {a}-{b}: + MDD        {st(u5|m,d,a,b)}"); print(f"{f} {a}-{b}: + MDD no200  {st(u5|m2,d,a,b)}")
    print(f"{f}: MDD days not already in CON: book rule {int((m&~u5).sum())} days in 27 years; no-200 version {int((m2&~u5).sum())} days")
