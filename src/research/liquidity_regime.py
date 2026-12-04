"""Doc 339 - ORIGINAL IDEA 2: Federal Reserve "net liquidity" as an on/off switch for the Nasdaq dip books.
Where it comes from: macro traders track net liquidity = the Fed's balance sheet (WALCL) minus the Treasury's cash account (WTREGEN) minus the reverse-repo
facility (RRPONTSYD). When the Treasury rebuilds its account or the Fed shrinks, cash leaves the banking system and shares tend to struggle; when it
flows back, dips are bought. Plain reason: it measures the cash actually available to buy the dip. Free weekly data from FRED (data_macro/).
RULE (fixed before the run): weekly values as of Wednesday, published Thursday 16:30 New York; used from the FOLLOWING MONDAY (no look-ahead).
Regime ON = net liquidity higher than 4 weeks earlier; OFF = lower. 13 weeks reported as a secondary, not picked from.
TESTS: (1) Nasdaq 100 and S&P 500 daily close-to-close returns on ON days against OFF days; (2) the Connors one-position book (doc 337) and the
IBS < 0.2 dip trades (doc 306), split by the regime on the entry day. Periods 2003-15 and 2016-Nov 2026 reported separately.
A filter is only PROPOSED if OFF is worse than ON in BOTH periods on the Nasdaq, and then counts only if the S&P 500 shows the same (unseen market).
REPORT money first: return per year earned in each regime, per period."""
import sys, numpy as np, pandas as pd
def fred(n): s = pd.read_csv(f"data_macro/{n}.csv", index_col=0, parse_dates=True).iloc[:, 0]; return pd.to_numeric(s, errors="coerce").dropna()
w = fred("WALCL"); tga = fred("WTREGEN").reindex(w.index, method="ffill"); rrp = (fred("RRPONTSYD") * 1000).reindex(w.index, method="ffill").fillna(0.0)
nl = (w - tga - rrp).dropna()
sys.argv = ["x"]; src = open("src/research/published_daily_index.py").read(); exec(src[:src.index("mk = {")])
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize(); d = d.astype(float).dropna(); return d[d.high > d.low]
def regime(idx, k):
    on = (nl > nl.shift(k)).astype(float); on[nl.shift(k).isna()] = np.nan
    on.index = on.index + pd.Timedelta(days=5)   # Wednesday value -> usable from the following Monday
    return on.reindex(idx, method="ffill")
for k in (4, 13):
    print(f"\n===== lookback {k} weeks" + (" [THE RULE]" if k == 4 else " (secondary)"))
    for nm in ("NDX", "SPX"):
        d = load(nm); c = d.close; r = c.pct_change(); on = regime(d.index, k)
        for a, b in (("2003", "2015"), ("2016", "2026")):
            x = r[a:b]; o = on[a:b]; yrs = len(x) / 252
            print(f"{nm} {a}-{b}: ON {o.mean()*100:.0f}% of days | market return earned on ON days {x[o == 1].sum()/yrs*100:+.1f}%/yr (mean {x[o == 1].mean()*1e4:+.1f} bp/day) | on OFF days {x[o == 0].sum()/yrs*100:+.1f}%/yr ({x[o == 0].mean()*1e4:+.1f} bp/day)")
        # dip books by regime at entry
        cnt = pd.Series(0, index=d.index); S = strategies(d)
        for s, (e, xf) in S.items():
            if s.startswith("IBS"): continue
            for _, row in trades(c, e.fillna(False), xf).iterrows():
                i = c.index.get_loc(row.t0); j = c.index.get_loc(row.t1); cnt.iloc[i + 1:j + 1] += 1
        held = cnt >= 1; ret = held * r.fillna(0) - held * FUND
        e, xf = S["IBS < 0.2"]; t = trades(c, e.fillna(False), xf); t["on"] = on.reindex(t.t0).values
        for a, b in (("2003", "2015"), ("2016", "2026")):
            z = ret[a:b]; o = on[a:b].shift(1); yrs = len(z) / 252; tt = t[(t.t0 >= a) & (t.t0 <= b + "-12-31")]
            print(f"   {nm} {a}-{b} Connors book: earned {z[o == 1].sum()/yrs*100:+.1f}%/yr in ON, {z[o == 0].sum()/yrs*100:+.1f}%/yr in OFF | IBS trades: ON n {int((tt.on == 1).sum())} mean {tt.r[tt.on == 1].mean()*100:+.2f}% , OFF n {int((tt.on == 0).sum())} mean {tt.r[tt.on == 0].mean()*100:+.2f}%")
print("\nlatest: net liquidity", round(nl.iloc[-1] / 1e6, 3), "trn on", nl.index[-1].date(), "| 4 weeks earlier", round(nl.iloc[-5] / 1e6, 3), "=> regime", "ON" if nl.iloc[-1] > nl.iloc[-5] else "OFF")
