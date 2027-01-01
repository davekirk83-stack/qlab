import sys; sys.dont_write_bytecode = True
from lib import *
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
EV = pd.read_csv(ROOT + "runs/research/geo_first_hours/event_times.csv", parse_dates=["first_headline_utc"])
D = {n: load(n) for n in SYM}
HZ = (1, 5, 15, 60, 240)
def moves(EV, shift=0):
    rows = []
    for name in SYM:
        t, o, h, l, c = D[name]
        for _, e in EV.iterrows():
            T = ep(e.first_headline_utc) + shift * 60
            i0 = np.searchsorted(t, T) - 1          # last bar strictly before T (proposer's convention)
            if i0 < 0 or T - t[i0] > 1800: continue
            r = dict(market=name, event=e.event, conf=e.confidence, T=pd.Timestamp(T, unit="s"))
            for m in HZ:
                p, j = px_at(t, c, T + m * 60); r[f"m{m}"] = EXP[name] * (p / c[i0] - 1) * 1e4 if j > i0 else np.nan
            p15, j15 = px_at(t, c, T + 15 * 60); p60, j60 = px_at(t, c, T + 3600); p240, j240 = px_at(t, c, T + 240 * 60)
            r["t15_240"] = EXP[name] * (p240 / p15 - 1) * 1e4 if (j15 >= 0 and j240 > j15) else np.nan
            r["t60_240"] = EXP[name] * (p240 / p60 - 1) * 1e4 if (j60 >= 0 and j240 > j60) else np.nan
            rows.append(r)
    return pd.DataFrame(rows)
def line(g, col): x = g[col].dropna(); return f"{x.mean():+6.1f}/{x.median():+6.1f}/{(x>0).mean():.0%} n{len(x)}"
P = moves(EV); P.to_csv(HERE + "my_event_moves.csv", index=False)
print("1. REPRODUCTION (mean/median/share expected way)")
for lab, X in (("all", P), ("high/medium", P[P.conf != "low"])):
    print(" ", lab)
    for name in SYM:
        g = X[X.market == name]; print(f"   {name:12s} n{len(g):2d} | " + " | ".join(f"+{m}m {line(g, f'm{m}')}" for m in HZ))
print(" F2 trades (before cost): buy at +15 / +60, sell at +240")
for name in ("US crude", "Brent", "Gold"):
    for lab, X in (("all", P), ("high/medium", P[P.conf != "low"]), ("low", P[P.conf == "low"])):
        g = X[X.market == name]; print(f"   {name:9s} {lab:12s} +15->240 {line(g,'t15_240')} t {tstat(g.t15_240):+.2f} | +60->240 {line(g,'t60_240')} t {tstat(g.t60_240):+.2f}")
g = P[P.market == "US crude"].sort_values("t15_240", ascending=False)
print(g[["event", "conf", "T", "m5", "m15", "m60", "m240", "t15_240", "t60_240"]].round(1).to_string(index=False))
x = g.t15_240.dropna().values
print(f" US crude +15->240: all {x.mean():+.1f}; without top1 {np.sort(x)[:-1].mean():+.1f}; top2 {np.sort(x)[:-2].mean():+.1f}; top3 {np.sort(x)[:-3].mean():+.1f}; without top3 and bottom3 {np.sort(x)[3:-3].mean():+.1f}")
gb = P[P.market == "Brent"].t15_240.dropna().values; print(f" Brent +15->240: all {gb.mean():+.1f}; w/o top1 {np.sort(gb)[:-1].mean():+.1f}; top2 {np.sort(gb)[:-2].mean():+.1f}; top3 {np.sort(gb)[:-3].mean():+.1f}")
# which events have no oil data
miss = set(EV.event) - set(g.dropna(subset=["t15_240"]).event); print(" events with no US crude +15->240:", miss)
print("\n2. TIMING SHIFTS (US crude / Brent; mean/median/share up)")
for sh in (-120, -60, -30, -15, 0, 15, 30, 60, 120):
    S = moves(EV, sh); out = []
    for name in ("US crude", "Brent"):
        for lab, X in (("all", S), ("h/m", S[S.conf != "low"])):
            gg = X[X.market == name]; out.append(f"{name[:5]} {lab}: +60m {gg.m60.mean():+6.1f} +240m {gg.m240.mean():+6.1f} | 15->240 {line(gg,'t15_240')}")
    print(f" shift {sh:+4d}m | " + " || ".join(out))
