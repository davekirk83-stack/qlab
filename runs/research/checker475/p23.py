import sys; sys.path.insert(0, "runs/research/checker475"); from common import *
rng = np.random.default_rng(4750); out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
CUT = 1.386
Y0 = pd.read_csv("data_nq_cache/nq_yf_5m.csv.gz", index_col=0, parse_dates=True); Y0.index = pd.to_datetime(Y0.index, utc=True); P("Yahoo rows", len(Y0), "dups", int(Y0.index.duplicated().sum()), "zero-vol", int((Y0.vol == 0).sum()))
Y0 = Y0[~Y0.index.duplicated()].sort_index(); Y = Y0[Y0.vol > 0].copy()
def csurge(v, n=20, strict=True):
    s = v / v.rolling(n).mean().shift(1)
    if strict:
        t = pd.Series(v.index, index=v.index); s = s.where((t - t.shift(n)) == pd.Timedelta(minutes=5 * n))
    return s
T = load_true("data_nq_cache/nq_true_delta_5m.csv.gz"); tv = T.vol.astype(float)
P("\n== C2 ==")
for sh in (-5, 0, 5):
    yy = Y.copy(); yy.index = yy.index + pd.Timedelta(minutes=sh); J = yy.join(T[["vol", "close", "high"]], how="inner", rsuffix="_t")
    P(f"  Yahoo index shifted {sh:+d} min: shared {len(J)}, close-change corr {J.close.diff().corr(J.close_t.diff()):.3f}, volume rank corr {J.vol.corr(J.vol_t, method='spearman'):.3f}, median |close diff| {np.median(np.abs(J.close - J.close_t)):.2f}, median close ratio {np.median(J.close / J.close_t):.4f}")
J = Y.join(T[["vol", "close"]], how="inner", rsuffix="_t"); r = J.vol / J.vol_t
P(f"  shared bars {len(J)} {J.index[0]} to {J.index[-1]}; volume ratio median {r.median():.3f}, 5-95% {r.quantile(.05):.3f}-{r.quantile(.95):.3f}, exact equal {100 * (J.vol == J.vol_t).mean():.0f}%, within 2% {100 * ((r - 1).abs() < .02).mean():.0f}%, off >10% {100 * ((r - 1).abs() > .1).mean():.1f}%")
ys = csurge(Y.vol.astype(float)); ts = csurge(tv); K = pd.DataFrame(dict(ys=ys, ts=ts)).dropna()
P(f"  surge (strict 20 consecutive bars): n {len(K)}, rank corr {K.ys.corr(K.ts, method='spearman'):.4f}, same side of cut {100 * ((K.ys >= CUT) == (K.ts >= CUT)).mean():.1f}%, disagreements {int(((K.ys >= CUT) != (K.ts >= CUT)).sum())}")
# on the simulated trades' signal bars in the overlap
C1 = pd.read_csv("runs/research/checker475/c1_trades.csv", parse_dates=["sb"]); c = C1[C1.sb >= Y.index[0]].copy(); c["ys"] = ys.reindex(pd.DatetimeIndex(c.sb)).values
cc = c.dropna(subset=["ys"]); P(f"  on simulated coil signal bars in the overlap: n {len(c)}, Yahoo reading for {len(cc)}, same side of cut {100 * ((cc.ys >= CUT) == (cc.vs20 >= CUT)).mean():.0f}%, rank corr {cc.ys.corr(cc.vs20, method='spearman'):.3f}")
P("  Yahoo price level check: first close %.1f (%s), close 20 Nov %.1f v true %.1f, last close %.1f (%s)" % (Y.close.iloc[0], Y.index[0].date(), Y.close[:"2026-11-20 21:55"].iloc[-1], T.close.iloc[-1], Y.close.iloc[-1], Y.index[-1].date()))
P("\n== C3 ==")
R = []
for d in ("ig_live", "ig_demo"):
    t = pd.read_csv(f"runs/{d}/coil_trades.csv", on_bad_lines="skip"); t["src"] = d; R.append(t)
R = pd.concat(R, ignore_index=True); R["sb"] = pd.to_datetime(R.signal_bar, utc=True, errors="coerce"); R["op"] = pd.to_datetime(R.opened, utc=True, errors="coerce"); R["pts"] = pd.to_numeric(R.pts, errors="coerce")
P("rows", len(R), "unparseable", int(R.sb.isna().sum() + R.pts.isna().sum()), "| by src", R.src.value_counts().to_dict(), "| signal bars from", R.sb.min(), "to", R.sb.max(), "| all after 20 Nov:", bool((R.sb > "2026-11-20 23:59").all()))
R = R.dropna(subset=["sb", "pts"]); P("opened - signal_bar (min) distribution:", ((R.op - R.sb).dt.total_seconds() / 60).round(0).value_counts().to_dict(), "| signal_bar minute%5 all zero:", bool((R.sb.dt.minute % 5 == 0).all()))
P("IG signal_close vs Yahoo close at index 0 / +5 / -5 (median abs diff, after removing the median basis):")
for sh in (0, 5, -5):
    yc = Y0.close.reindex(pd.DatetimeIndex(R.sb + pd.Timedelta(minutes=sh))).values; d_ = R.signal_close.values - yc; d_ = d_[~np.isnan(d_)]; P(f"   Yahoo bar at signal_bar{sh:+d}min: n {len(d_)}, basis median {np.median(d_):+.1f}, MAD about basis {np.median(np.abs(d_ - np.median(d_))):.2f}")
both = R[R.src == "ig_live"].merge(R[R.src == "ig_demo"], on="sb", suffixes=("_l", "_d"))
P(f"signal bars traded on both: {len(both)}; same side {int((both.side_l == both.side_d).sum())}; pts correlation {both.pts_l.corr(both.pts_d):.2f}; mean |pts diff| {(both.pts_l - both.pts_d).abs().mean():.1f}; same sign of result {int((np.sign(both.pts_l) == np.sign(both.pts_d)).sum())}; live mean {both.pts_l.mean():+.1f} demo mean {both.pts_d.mean():+.1f}")
P(f"live-only bars {len(set(R.sb[R.src == 'ig_live']) - set(R.sb[R.src == 'ig_demo']))}, demo-only bars {len(set(R.sb[R.src == 'ig_demo']) - set(R.sb[R.src == 'ig_live']))}; live period {R.sb[R.src == 'ig_live'].min().date()} to {R.sb[R.src == 'ig_live'].max().date()}, demo {R.sb[R.src == 'ig_demo'].min().date()} to {R.sb[R.src == 'ig_demo'].max().date()}")
yv = Y.vol.astype(float); YS = dict(strict=csurge(yv), loose=csurge(yv, strict=False)); YS["prev"] = YS["strict"].shift(1).where(pd.Series(Y.index, index=Y.index).diff() == pd.Timedelta(minutes=5))
st = lambda g: f"n {len(g):2d} {g.pts.mean():+6.1f} won {100 * (g.pts > 0).mean():.0f}% tot {g.pts.sum():+.0f}" if len(g) else "n 0"
def perm(y, m, n=20000):
    if m.sum() < 2 or (~m).sum() < 2: return np.nan, np.nan
    gap = y[~m].mean() - y[m].mean(); yy = y.copy(); c = 0
    for _ in range(n): rng.shuffle(yy); c += (yy[~m].mean() - yy[m].mean()) >= gap
    return gap, (c + 1) / (n + 1)
def dedupe(kind):
    if kind == "live-preferred": return pd.concat([R[R.src == "ig_live"], R[R.src == "ig_demo"]]).drop_duplicates("sb", keep="first")
    if kind == "demo-preferred": return pd.concat([R[R.src == "ig_demo"], R[R.src == "ig_live"]]).drop_duplicates("sb", keep="first")
    if kind == "live only": return R[R.src == "ig_live"]
    if kind == "demo only": return R[R.src == "ig_demo"]
    if kind == "both (not independent)": return R
    if kind == "average of live and demo per bar": g = R.groupby("sb", as_index=False).pts.mean(); return g
def split(D, s, lab):
    D = D.copy(); D["ys"] = s.reindex(pd.DatetimeIndex(D.sb)).values; k = D.dropna(subset=["ys"]); lo = (k.ys < CUT).values; gap, p = perm(k.pts.values.copy(), lo)
    P(f"  {lab:46s} read {len(k):2d}/{len(D):2d} | below {st(k[lo])} | at/above {st(k[~lo])} | gap {gap:+6.1f} one-sided perm p {p:.3f}"); return D
P("\nheadline rebuild (live-preferred, strict surge, Yahoo bar = signal_bar):"); D0 = split(dedupe("live-preferred"), YS["strict"], "live-preferred")
k = D0.dropna(subset=["ys"]); q = k.ys.quantile([1 / 3, 2 / 3]).values; P(f"  thirds (cuts {q[0]:.2f}/{q[1]:.2f}): " + " | ".join(st(g) for g in (k[k.ys < q[0]], k[(k.ys >= q[0]) & (k.ys < q[1])], k[k.ys >= q[1]])))
a, b = k.pts[k.ys >= CUT], k.pts[k.ys < CUT]; P(f"  Welch t {(a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b)):.2f}; rank corr surge~pts {k.ys.corr(k.pts, method='spearman'):+.2f}; pts std {k.pts.std():.1f}")
P("dedupe variants:")
for kind in ("live-preferred", "demo-preferred", "live only", "demo only", "both (not independent)", "average of live and demo per bar"): split(dedupe(kind), YS["strict"], kind)
P("alignment variants (live-preferred): Yahoo bar read at signal_bar + shift")
for sh in (0, 5, -5):
    s = YS["strict"].copy(); s.index = s.index - pd.Timedelta(minutes=sh); split(dedupe("live-preferred"), s, f"shift {sh:+d} min")
P("surge definition variants (live-preferred):"); split(dedupe("live-preferred"), YS["loose"], "loose (previous 20 available bars, gaps allowed)"); split(dedupe("live-preferred"), YS["prev"], "bar BEFORE the signal bar (strict)")
for c_ in (1.2, 1.3, 1.5, 1.75):
    lo = k.ys < c_; P(f"  cut {c_}: below {st(k[lo])} | above {st(k[~lo])}")
# the missing 15
D0["why"] = np.where(D0.ys.notna(), "read", np.where(~D0.sb.isin(Y0.index), "bar absent from Yahoo", np.where(D0.sb.map(lambda x: Y0.vol.get(x, 1)) == 0, "Yahoo volume zero", "fewer than 20 consecutive prior bars")))
P("\nwhy no reading:", D0.why.value_counts().to_dict()); mis = D0[D0.ys.isna()]; P(f"  missing 15: {st(mis)} | by src {mis.src.value_counts().to_dict()} | UTC hours {sorted(mis.sb.dt.hour.tolist())} | dates {mis.sb.dt.date.value_counts().sort_index().to_dict()}")
P(f"  read 50: UTC hours histogram {k.sb.dt.hour.value_counts().sort_index().to_dict()}")
D0["yl"] = YS["loose"].reindex(pd.DatetimeIndex(D0.sb)).values; P(f"  missing ones under the loose definition: read {int(mis.index.isin(D0.dropna(subset=['yl']).index).sum())}")
gy = pd.Series(Y.index).diff().dt.total_seconds().div(60); P("Yahoo gaps >5 min:", int((gy > 5).sum()), "| per-day bar counts (min/median/max):", Y.groupby(Y.index.date).size().agg(["min", "median", "max"]).to_dict(), "| zero-vol bars by UTC hour:", Y0[Y0.vol == 0].index.hour.value_counts().sort_index().to_dict())
# by date / 24 Dec / contract roll
P("trades by date (read ones): " + "; ".join(f"{d_}: n{len(g)} {g.pts.sum():+.0f}" for d_, g in k.groupby(k.sb.dt.date)))
x = k[k.sb >= "2026-12-24"]; P("24 Dec trades:", len(x), st(x) if len(x) else "", "| Yahoo bars 24 Dec:", int((Y.index.date == pd.Timestamp('2026-12-24').date()).sum()), "last", Y.index[-1])
dv = Y.vol.groupby(Y.index.date).sum(); P("Yahoo daily volume around the Dec roll (Dec contract expiry 3rd Fri = 18 Dec; roll ~ 14 Dec):", {str(a): int(b) for a, b in dv.items() if str(a) >= "2026-12-07"})
jump = Y.close.diff().abs(); P("largest 5-min close jumps in Yahoo Dec (a continuous-contract switch would show):", jump["2026-12-01":].nlargest(4).round(1).to_dict())
P("IG signal_close minus Yahoo close by date (basis; a step = contract switch):", (pd.Series(R.signal_close.values - Y0.close.reindex(pd.DatetimeIndex(R.sb)).values, index=R.sb.dt.date).groupby(level=0).median().round(0)).to_dict())
# leave-one-out / top trade influence and day-cluster
lo = (k.ys < CUT).values; y = k.pts.values; P("leave-one-day-out gap:", {str(d_): round(y[(k.sb.dt.date != d_).values & ~lo].mean() - y[(k.sb.dt.date != d_).values & lo].mean(), 1) for d_ in sorted(set(k.sb.dt.date))})
P("below-cut trades:", [(str(a)[5:16], s_[3:], round(p, 1), round(v, 2)) for a, s_, p, v in zip(k.sb[lo], k.src[lo], k.pts[lo], k.ys[lo])])
open("runs/research/checker475/p23.txt", "w").write("\n".join(out) + "\n")
