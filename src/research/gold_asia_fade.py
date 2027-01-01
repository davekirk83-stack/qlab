"""Doc 543: gold, fade big 5-minute jumps in Asian hours. Rules: runs/research/gold_asia_fade/RULES.md. Usage: python gold_asia_fade.py build | judge K exit stop"""
import numpy as np, pandas as pd, glob, sys, warnings; warnings.filterwarnings("ignore")
def load(sym):
    x = pd.concat([pd.read_csv(f, usecols=["ts", "close"]) for f in sorted(glob.glob(f"data_dukas/{sym}_*1m.csv.gz"))]); x["ts"] = pd.to_datetime(x.ts); return x.drop_duplicates("ts").set_index("ts").sort_index().close.astype(float)
class M:
    def __init__(s, sym, cost):
        s.p = load(sym); s.t = s.p.index.values.astype("datetime64[s]").astype(np.int64); s.v = s.p.values; s.n = len(s.v); s.cost = cost
        j5 = np.minimum(np.searchsorted(s.t, s.t - 300), s.n - 1); s.j5 = j5; ok = s.t[j5] == s.t - 300; s.r5 = np.where(ok, s.v / s.v[j5] - 1, np.nan)
        s.ratio = np.abs(s.r5) / pd.Series(np.abs(s.r5)).rolling(7200, min_periods=3000).mean().shift(5).values; s.hour = s.p.index.hour.values
    def alarms(s, K):
        out = []; last = -10 ** 12
        for i in np.where((s.ratio >= K) & ((s.hour >= 22) | (s.hour < 7)))[0]:
            if s.t[i] - last < 4 * 3600: continue
            last = s.t[i]
            if i + 1 < s.n and s.t[i + 1] - s.t[i] <= 180: out.append(i)
        return out
    def one(s, ie, side, exit_, stop, jump, pre):
        """trade entered at index ie (close), side +1/-1. exit_: minutes, 'ldn' (07:00 UTC), ('full'|'half', minutes). stop: None or multiple of the jump size beyond entry."""
        e = s.v[ie]; tgt = None; H = exit_
        if isinstance(exit_, tuple): H = exit_[1]; tgt = pre if exit_[0] == "full" else (e + pre) / 2
        if H == "ldn":
            d = pd.Timestamp(s.t[ie], unit="s"); end = d.normalize() + pd.Timedelta(hours=7); end = end if end > d else end + pd.Timedelta(days=1); te = int(end.value // 10 ** 9)
        else: te = s.t[ie] + H * 60
        je = np.searchsorted(s.t, te, side="right") - 1
        if je <= ie: return np.nan
        seg = s.v[ie + 1:je + 1]; px = seg[-1]; k = len(seg)
        if stop is not None:
            sl = e - side * stop * jump * e; h = np.where(seg <= sl)[0] if side == 1 else np.where(seg >= sl)[0]
            if len(h): k = h[0]; px = seg[k]
        if tgt is not None and side * (tgt - e) > 0:
            h = np.where(seg[:k + 1] >= tgt)[0] if side == 1 else np.where(seg[:k + 1] <= tgt)[0]
            if len(h): px = tgt
        return side * (px / e - 1) * 1e4 - 2 * s.cost
    def run(s, K, exit_, stop, control=False):
        R = []
        for i in s.alarms(K):
            side = -int(np.sign(s.r5[i])); jump = abs(s.r5[i]); ie = i + 1; r = s.one(ie, side, exit_, stop, jump, s.v[s.j5[i]]); c = np.nan
            if control:
                cs = []
                for d in range(1, 29):
                    j = np.searchsorted(s.t, s.t[ie] - d * 86400)
                    if j < s.n and s.t[j] == s.t[ie] - d * 86400: cs.append(s.one(j, side, exit_ if not isinstance(exit_, tuple) else exit_[1], stop, jump, None))
                    if len(cs) >= 20: break
                c = np.nanmean(cs) if cs else np.nan
            R.append(dict(ts=s.p.index[i], side=side, jump_bp=jump * 1e4, r=r, ctrl=c))
        return pd.DataFrame(R).dropna(subset=["r"])
def ts_(x): x = x.dropna(); return x.mean() / (x.std() / len(x) ** .5) if len(x) > 3 and x.std() > 0 else np.nan
def line(lab, g):
    if len(g) < 8: return f"  {lab:34s} n {len(g)}"
    d = g.groupby(g.ts.dt.date).r.mean(); L, S = g[g.side == 1], g[g.side == -1]
    s = f"  {lab:34s} n {len(g):4d} | net {g.r.mean():+6.1f}bp (t {ts_(d):+4.1f}) median {g.r.median():+5.1f} won {(g.r>0).mean():.0%} worst {g.r.min():+5.0f} | longs {len(L)} {L.r.mean():+6.1f} | shorts {len(S)} {S.r.mean():+6.1f}"
    if g.ctrl.notna().any(): x = (g.r - g.ctrl).dropna(); s += f" | control {g.ctrl.mean():+5.1f}, ahead {x.mean():+5.1f} (t {ts_(x):+.1f}); shorts ahead {(S.r-S.ctrl).mean():+5.1f}"
    return s
if __name__ == "__main__":
    mode = sys.argv[1]; G = M("XAUUSD", 1.5)
    if mode == "build":
        print("BUILD 2020-2022 only (gold)")
        for K in (6, 8, 10):
            for ex in (60, 120, 240, 480, "ldn", ("full", 240), ("half", 240), ("full", 480)):
                for st in (None, 1, 2):
                    g = G.run(K, ex, st); g = g[g.ts < "2023"]; print(line(f"K{K} exit {ex} stop {st}", g), flush=True)
    else:
        K = int(sys.argv[2]); ex = eval(sys.argv[3]); st = eval(sys.argv[4]); g = G.run(K, ex, st, control=True); g.to_csv("runs/research/gold_asia_fade/trades_gold.csv", index=False)
        print(f"VERSION K{K} exit {ex} stop {st}"); print(line("gold build 2020-22", g[g.ts < "2023"])); print(line("gold JUDGED 2023-26", g[g.ts >= "2023"]))
        for y, q in g.groupby(g.ts.dt.year): print(line(f"   {y}", q))
        j = g[g.ts >= "2023"]; print("  examples (judged): best 3, worst 3, 4 typical"); print(pd.concat([j.nlargest(3, "r"), j.nsmallest(3, "r"), j.sort_values("r").iloc[len(j)//2-2:len(j)//2+2]]).round(1).to_string(index=False))
        eq = j.r.cumsum(); print(f"  judged: total {j.r.sum():+.0f}bp, worst fall {(eq - eq.cummax()).min():.0f}bp, trades a year {len(j)/4:.0f}")
        S = M("XAGUSD", 3.0); s = S.run(K, ex, st, control=True); s.to_csv("runs/research/gold_asia_fade/trades_silver.csv", index=False); print(line("SILVER unseen, all years", s)); print(line("   silver 2020-22", s[s.ts < "2023"])); print(line("   silver 2023-26", s[s.ts >= "2023"]))
