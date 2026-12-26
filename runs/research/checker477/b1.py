import glob, sys, numpy as np, pandas as pd
sys.dont_write_bytecode = True
R = "/home/claude/qlab/"; O = R + "runs/research/checker477/"
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
LOCAL = {"US500": "SPX", "NQ": "NDX", "WALLST": "DJI", "GOLD": "GOLD", "DAX": "DAX", "FTSE": "FTSE"}
H = {}
for k, v in LOCAL.items():
    d = pd.read_csv(R + f"data_daily/{v}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); H[k] = d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float)
J = pd.read_csv(R + "runs/research/checker467/jobpx.csv.gz", parse_dates=["date"])
P("(1) bridge quality: official daily close v Dukascopy 'cash close' (2020-2026). basis = log(official close / p_cash_close); a good bridge has a basis that barely moves day to day")
for k in LOCAL:
    j = J[J.market == k].set_index("date"); h = H[k]; x = pd.concat([h.close.rename("off"), h.open.rename("offo"), j], axis=1).dropna(subset=["off", "p_cash_close"]); x = x[x.index >= "2020-01-06"]
    b = np.log(x.off / x.p_cash_close); db = b.diff().dropna()
    ro = np.log(x.off).diff(); rd = np.log(x.p_cash_close).diff()
    # open: official open v 09:35/08:05 job price in official units
    oj = x.off.shift(1) * x.p_open_job / x.p_cash_close.shift(1); go = np.log(oj / x.offo).dropna()
    cj = np.log(x.p_close_job / x.p_cash_close).dropna()
    P(f"  {k:6s} days {len(x)}  basis day-to-day sd {1e4 * db.std():6.1f} bp, |change|>50bp on {int((db.abs() > .005).sum())} days, >100bp {int((db.abs() > .01).sum())}; corr of daily returns {ro.corr(rd):.4f} | job-open v official open: mean {1e4 * go.mean():+.1f} bp sd {1e4 * go.std():.0f} | close job v cash close: mean {1e4 * cj.mean():+.1f} bp sd {1e4 * cj.std():.0f} | nbars median {int(x.nbars.median())}, days under 300 bars {int((x.nbars < 300).sum())}")
# fallbacks: market-days in the official calendar with no usable job price
days = sorted(set(H["US500"].index) | set(H["DAX"].index)); days = [d for d in days if pd.Timestamp("2020-01-06") <= d <= pd.Timestamp("2026-11-25")]
J = J.sort_values(["market", "date"]); J["prevc"] = J.groupby("market").p_cash_close.shift(1); JJ = J.set_index(["market", "date"])
miss = []
for k in LOCAL:
    for d in days:
        if d not in H[k].index: continue
        if (k, d) not in JJ.index: miss.append((k, d, "both")); continue
        r = JJ.loc[(k, d)]; mo = not np.isfinite(r.p_open_job / r.prevc) if r.prevc else True; mc = not np.isfinite(r.p_close_job / r.p_cash_close)
        if mo or mc: miss.append((k, d, "both" if mo and mc else "open" if mo else "close"))
Mi = pd.DataFrame(miss, columns=["market", "date", "phase"]); Mi.to_csv(O + "fallbacks.csv", index=False)
P("\n(4) market-days with no job price (my count):", len(Mi), "; by market x phase:", Mi.groupby(["market", "phase"]).size().to_dict()); P("   by year:", Mi.date.dt.year.value_counts().sort_index().to_dict()); P("   official-data days per market:", {k: sum(d in H[k].index for d in days) for k in LOCAL})
P("   sample:", [(a, str(b.date()), c) for a, b, c in miss[:12]])
# GOLD: which New York time does the official GC=F close line up with?
g = pd.concat([pd.read_csv(f, usecols=["ts", "open", "close"]) for f in sorted(glob.glob(R + "data_dukas/XAUUSD_20*1m.csv.gz")) if int(f.split("_")[-2]) >= 2020]); g["ts"] = pd.to_datetime(g.ts); g = g.drop_duplicates("ts").set_index("ts").sort_index()
g.index = g.index.tz_localize("UTC").tz_convert("America/New_York"); g["day"] = g.index.normalize().tz_localize(None); g["hm"] = g.index.strftime("%H:%M")
def at(t):
    x = g[(g.hm >= t) & (g.hm < f"{t[:2]}:{int(t[3:]) + 10:02d}")]; return x.groupby("day").open.first()
T = {t: at(t) for t in ["09:35", "12:00", "13:30", "14:30", "15:40", "15:50", "16:30", "16:50"]}; T["16:00(last bar before)"] = g[(g.hm >= "09:30") & (g.hm < "16:00")].groupby("day").close.last()
P("\n(1b) GOLD: day-to-day sd of log(official GC=F close / XAUUSD at time t, New York) - the smallest is the time the official close really belongs to")
hg = H["GOLD"].close
for t, s in T.items():
    x = pd.concat([hg.rename("off"), s.rename("x")], axis=1).dropna(); x = x[x.index >= "2020-01-06"]; db = np.log(x.off / x.x).diff().dropna(); P(f"   {t:24s} sd {1e4 * db.std():6.1f} bp  (days {len(x)})")
pd.DataFrame(T).to_csv(O + "gold_times.csv")
open(O + "b1_out.txt", "w").write("\n".join(out) + "\n")
