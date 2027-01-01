import pandas as pd, numpy as np, sys
sys.path.insert(0,"runs/research/vol_rsi"); from run import ld, rsi
q=ld("QQQ").pct_change().shift(-1)
def st(v): return f"{v.mean()*1e4:+7.1f}bp t {v.mean()/v.std()*np.sqrt(len(v)):+5.1f} n {len(v):3d}" if len(v)>5 else f"      n {len(v):3d}            "
for nm in ("VIXM","VIXY"):
    c=ld(nm); r=c.pct_change().shift(-1)
    for mode in "AB":
        pos=tot=0; print(f"\n{nm} trigger {mode} ({'RSI >= X' if mode=='A' else 'cross up through X'})")
        for n in range(2,8):
            R=rsi(c,n)
            for X in (80,85,90,95):
                s=(R>=X) if mode=="A" else (R.shift(1)<X)&(R>=X); t=(r[s]-0.001).dropna(); b=t[:'2018']; j=t['2019':]
                if len(j)>5: tot+=1; pos+= j.mean()>0
                qq=q.reindex(t.index)
                print(f" RSI{n} {X}: build {st(b)} | judged {st(j)} | all {st(t)} win {(t>0).mean():.0%} | sum all {t.sum()*100:+.0f}% | next-day US Tech 100 {qq.mean()*1e4:+.0f}bp, fell {(qq<0).mean():.0%}, corr {t.corr(qq):+.2f}")
        print(f" cells positive in judged period: {pos} of {tot}")
