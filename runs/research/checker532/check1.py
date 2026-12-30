"""Part 1: reproduction, date corrections, additions, combined, baselines, merged, placebo, multiple testing."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, "/home/claude/qlab/runs/research/checker532")
from lib import *
rng = np.random.default_rng(532)
M = {k: Mkt(k, p, kind) for k, (p, kind) in load_markets().items()}
cal = M["SPX"].p.index
G = R + "runs/research/geo_playbook/"
E0 = pd.read_csv(G + "events.csv"); E0 = E0[E0.date != "2026-12-28"].reset_index(drop=True)
C = pd.read_csv(R + "runs/research/checker532/date_corrections.csv")
E1 = E0.copy(); E1["date"] = E1.date.replace(dict(zip(C.old_date, C.new_date)))
A = pd.read_csv(R + "runs/research/checker532/additions.csv")
A["conf"] = A.note.fillna("").str.contains("CONFOUNDED")
Aclean = A[~A.conf].drop(columns=["note", "conf"]).reset_index(drop=True)
Aall = A.drop(columns=["note", "conf"])
ALL = pd.concat([E1, Aclean]).sort_values("date").reset_index(drop=True)
ALLm = merge_overlap(ALL, cal); E0m = merge_overlap(E0, cal)
for d in (E0, E1, Aclean, Aall, ALL, ALLm, E0m):
    d["date"] = d["date"].astype(str)

# headline lines: (label, market, column, filter)
f_all = lambda e: e.index == e.index
LINES = [
    ("a1 gold on the day, all", "GOLD", "d0", f_all),
    ("a2 gold next day, all", "GOLD", "f1", f_all),
    ("b1 S&P +20d, all", "SPX", "f20", f_all),
    ("b2 Nasdaq +20d, all", "NDQ", "f20", f_all),
    ("b3 S&P +20d, strikes", "SPX", "f20", lambda e: e.kind == "strike"),
    ("b4 Nasdaq +20d, strikes", "NDQ", "f20", lambda e: e.kind == "strike"),
    ("b5 DAX on the day, all", "DAX", "d0", f_all),
    ("b6 DAX +20d, all", "DAX", "f20", f_all),
    ("c1 Brent on the day, unannounced", "BRENT", "d0", lambda e: e.announced == 0),
    ("c2 WTI on the day, unannounced", "WTI", "d0", lambda e: e.announced == 0),
    ("c3 Brent +60d, unannounced", "BRENT", "f60", lambda e: e.announced == 0),
    ("c4 WTI +60d, unannounced", "WTI", "f60", lambda e: e.announced == 0),
    ("c5 Brent +60d, no supply risk", "BRENT", "f60", lambda e: e.supply == 0),
    ("c6 WTI +60d, no supply risk", "WTI", "f60", lambda e: e.supply == 0),
    ("c7 WTI +5d, war outbreaks", "WTI", "f5", lambda e: e.kind == "war"),
    ("c8 Brent +5d, war outbreaks", "BRENT", "f5", lambda e: e.kind == "war"),
    ("c9 WTI on the day, announced", "WTI", "d0", lambda e: e.announced == 1),
    ("c10 Brent on the day, announced", "BRENT", "d0", lambda e: e.announced == 1),
    ("d1 VIX +20d, all", "VIX", "f20", f_all),
    ("e1 10y yield on the day", "Y10", "d0", f_all),
    ("e2 dollar on the day", "USD", "d0", f_all),
    ("e3 dollar +60d", "USD", "f60", f_all),
    ("e4 bitcoin +20d", "BTC", "f20", f_all),
]


def run(E, title, placebo=0):
    print(f"\n===== {title} ({len(E)} events)")
    out = {}
    for lab, mk, c, f in LINES:
        m = M[mk]; X = m.moves(E[f(E)])
        lo, hi = m.mm[c].quantile(.01), m.mm[c].quantile(.99)
        d = stat(X, m, c, wins=(lo, hi)); out[lab] = d
        s = fmt(d, "%" if m.kind == "pct" else "pt")
        if d and placebo:
            # random dates matched to each event's calendar year; statistic = mean raw move
            Y = X.dropna(subset=[c]); yrs = Y["day"].dt.year.values
            pools = {y: m.mm[c].values[(m.years == y)] for y in np.unique(yrs)}
            pools = {y: v[~np.isnan(v)] for y, v in pools.items()}
            sims = np.zeros(placebo)
            for y in np.unique(yrs):
                k = (yrs == y).sum()
                sims += rng.choice(pools[y], size=(placebo, k)).sum(axis=1)
            sims /= len(yrs)
            pct = (sims < Y[c].mean()).mean()
            p2 = 2 * min(pct, 1 - pct)
            s += f" | placebo pctile {pct:5.1%} (2-sided p {p2:.3f}; placebo mean {sims.mean():+.2f})"
        if d:
            s += f" | winsor excess {d['wex']:+.2f} t {d['wt']:+.1f} | median excess {d['exmed']:+.2f}"
        print(f"  {lab:34s} {s}")
    return out


r0 = run(E0, "1. PROPOSER LIST AS GIVEN (reproduction)", placebo=2000)
r1 = run(E1, "2. PROPOSER LIST, MY 4 DATE CORRECTIONS", placebo=0)
ra = run(Aclean, "3a. MY ADDITIONS ALONE (excl. 2 confounded)", placebo=2000)
run(Aall, "3a'. MY ADDITIONS incl. the 2 confounded (Black Monday 1987, 13 May 2019)")
rc = run(ALL, "3b. COMBINED (proposer corrected + additions clean)", placebo=2000)
rm0 = run(E0m, "5a. PROPOSER LIST, OVERLAPS MERGED (first of any within 20 trading days)", placebo=2000)
rm = run(ALLm, "5b. COMBINED, OVERLAPS MERGED", placebo=2000)
run(E0[E0.kind != "terror"], "2b. PROPOSER LIST WITHOUT TERROR ATTACKS")
SOFT = ["2011-02-21", "2013-08-27", "2016-01-04", "2017-08-09", "2017-06-05", "2020-06-16"]
run(E0[~E0.date.isin(SOFT)], "2c. PROPOSER LIST WITHOUT 6 SOFT/NON-MILITARY ROWS (Libya uprising, Syria scare, Saudi-Iran rupture, fire and fury, Qatar, Galwan)")
for nm, EE in (("since 2014", ALL[ALL.date >= "2014"]), ("before 2014", ALL[ALL.date < "2014"])):
    run(EE, f"3c. COMBINED {nm}")
print("\nevents per list: proposer", len(E0), "| merged", len(E0m), "| additions", len(Aclean), "| combined", len(ALL), "| combined merged", len(ALLm))
print("proposer events dropped by merging:", ", ".join(sorted(set(E0.date) - set(E0m.date))))
print("kinds combined:", ALL.kind.value_counts().to_dict(), "| strikes proposer", (E0.kind == "strike").sum(), "merged", (E0m.kind == "strike").sum())

# ---------- sanity check of dates with VIX / gold / oil around each proposer date
print("\n===== 2. DATE SANITY (proposer list): VIX change and gold/WTI % on day-1, day 0, day+1 (S&P calendar)")
for _, e in pd.read_csv(G + "events.csv").iterrows():
    row = f"  {e.date} {pd.Timestamp(e.date).day_name()[:3]} {e['name'][:38]:38s}"
    for mk in ("SPX", "VIX", "GOLD", "WTI"):
        m = M[mk]; i = ev_index(m.p, [e.date])[0]
        if i < 2: row += f" | {mk} n/a"; continue
        vals = [m.mm.d0.iloc[j] if j < len(m.p) else np.nan for j in (i - 1, i, i + 1)]
        tag = "" if m.p.index[i] == pd.Timestamp(e.date) else f"[{str(m.p.index[i].date())[5:]}]"
        row += f" | {mk}{tag} " + "/".join(f"{v:+.1f}" for v in vals)
    print(row)

# ---------- multiple testing
S = pd.read_csv(G + "summary.csv"); S = S[S.group != "GPR objective"]
n_cells = len(S); n_t2 = (S.t.abs() >= 2).sum()
strict = S[(S.t.abs() >= 2) & (np.sign(S.h1) == np.sign(S.h2)) & (np.sign(S.h2) == np.sign(S.excess)) & (np.where(S.excess > 0, S.up, 1 - S.up) >= .6)]
print(f"\n===== 5c. MULTIPLE TESTING: proposer grid has {n_cells} cells (groups x markets x horizons); |t|>=2 in {n_t2} ({n_t2/n_cells:.1%}); passing t+halves+60% marks: {len(strict)}")
print("   by group:", S[S.t.abs() >= 2].groupby("group").size().to_dict())
# placebo of the whole grid: same labels, dates replaced by random trading days in the same year
splits = {"all": lambda e: e.index == e.index, "strike": lambda e: e.kind == "strike", "war": lambda e: e.kind == "war", "crisis": lambda e: e.kind == "crisis", "terror": lambda e: e.kind == "terror",
          "striker": lambda e: e.us_role == "striker", "notstriker": lambda e: e.us_role != "striker", "sup1": lambda e: e.supply == 1, "sup0": lambda e: e.supply == 0,
          "me": lambda e: e.region == "mideast", "other": lambda e: e.region == "other", "ann": lambda e: e.announced == 1, "unann": lambda e: e.announced == 0,
          "usstrike": lambda e: (e.kind == "strike") & (e.us_role == "striker"), "s2014": lambda e: e.date >= "2014", "b2014": lambda e: e.date < "2014"}


def grid_count(E):
    nt = ns = nc = 0
    for mk, m in M.items():
        X = m.moves(E)
        for g, f in splits.items():
            Y = X[f(X)].sort_values("date")
            if len(Y) < 5: continue
            for c in COLS:
                x = Y[c].dropna()
                if len(x) < 5: continue
                ex = x - m.base[c]; t = tstat(ex); nc += 1
                if abs(t) >= 2:
                    nt += 1; h = len(x) // 2; s = np.sign(ex.mean())
                    if np.sign(ex.iloc[:h].mean()) == s == np.sign(ex.iloc[h:].mean()) and ((x > 0).mean() if s > 0 else (x < 0).mean()) >= .6: ns += 1
    return nc, nt, ns


print("   my recount on the real dates (cells, |t|>=2, strict):", grid_count(E0))
yrs_cal = pd.Series(cal.year, index=cal)
sims = []
for k in range(300):
    Ep = E0.copy()
    newd = []
    for d in pd.to_datetime(E0.date):
        pool = cal[(cal.year == d.year)]
        newd.append(str(pool[rng.integers(len(pool))].date()))
    Ep["date"] = newd
    sims.append(grid_count(Ep))
sims = np.array(sims)
print(f"   placebo (300 random date sets, same years, same type labels): |t|>=2 cells mean {sims[:,1].mean():.0f} (5-95%: {np.percentile(sims[:,1],5):.0f}-{np.percentile(sims[:,1],95):.0f}); strict mean {sims[:,2].mean():.0f} (5-95%: {np.percentile(sims[:,2],5):.0f}-{np.percentile(sims[:,2],95):.0f}); cells {sims[:,0].mean():.0f}")
print(f"   share of placebo sets with at least as many |t|>=2 cells as the real list: {(sims[:,1] >= grid_count(E0)[1]).mean():.1%}; strict: {(sims[:,2] >= grid_count(E0)[2]).mean():.1%}")
