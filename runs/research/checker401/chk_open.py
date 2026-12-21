from lib import *
for n in IDX:
    d=load_idx(n); pc=d.close.shift(1)
    eq=(abs(d.open/pc-1)<1e-7).mean(); bad=((d.open>d.high*1.0001)|(d.open<d.low*0.9999)|(d.open<=0)).mean()
    flat=(d.high==d.low).mean()
    gap=(d.open/pc-1).abs().median()*1e4; rng=((d.high-d.low)/d.close).median()*1e4
    e10=(abs(d.open/pc-1)<1e-7)['2010':].mean()
    print(f"{n:8s} {d.index[0].date()} {d.index[-1].date()} n={len(d)} open==prevclose {eq:.2%} (2010+ {e10:.2%}) open outside HL {bad:.2%} H==L {flat:.2%} med|gap| {gap:.1f}bp med range {rng:.0f}bp maxret {d.close.pct_change().abs().max():.2f}")
