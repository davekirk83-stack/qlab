"""Doc 516 - CARRY on the pairs IG actually deals (doc 510 lead; doc 515 scan). RULES, COSTS AND PASS MARKS WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
UNIVERSE (IG quotes each against the dollar or euro as a daily bet, doc 515): MXN ZAR TRY HUF PLN CZK IDR KRW THB ILS CNY SGD and the majors AUD CAD CHF EUR
  GBP JPY NOK NZD SEK. Not on IG, so out: BRL INR COP CLP.
DATA  BIS month-end dollar rates and central-bank policy rates, 2000 - Nov 2026 (as doc 510). Month return of a currency against the dollar = spot move +
  (its policy rate - the US policy rate) / 12. Caution carried from doc 510: the policy rate is not exactly what a holder earns (Turkey 2021-23 worst).
BOOK  Each month-end rank the universe by policy-rate gap to the dollar. Long the top N, short the bottom N, equal weight, 1 unit long and 1 unit short
  (dollar-neutral). Held one month.
COSTS  spread: half the IG spread measured on 29 Dec 2026 on every unit of weight changed: MXN 4.5bp ZAR 5 TRY 3 (measured 1; floor 3) HUF 6 PLN 6 CZK 11
  IDR 11 KRW 15 THB 6 ILS 30 CNY 3 SGD 3 NOK 5 SEK 5, other majors 1.5.
  financing, charged on EVERY leg, long or short, per year of holding:  CASE A (as measured on IG's rand forwards, doc 514): 1.3% emerging, 0.8% majors.
  CASE B (harsh): 2.5% emerging, 1.0% majors.
CHOICES, fitted on 2000-2017 ONLY (case A, by t-statistic of monthly net return):  N in 2, 3, 4;  longs must have a gap above 0 / above 3 points (fewer longs
  if not enough qualify; flat if none);  Turkey in or out (its policy rate misstated what a holder earned).  12 versions. The best is frozen.
RISK SWITCH (definition fixed in doc 510, not tuned): hold only when VIX at the last month-end was below its 12-month average AND the unswitched book's own
  running total is above its 10-month average. Reported with and without.
JUDGED RUN: the frozen version on 2018 - Nov 2026, once. NOTE: doc 510 already looked at a top-3 v bottom-3 book on the wider universe over these years
  (+2.9% a year, +5.2% switched), so this period is not untouched; the independent check must weigh that.
PASS MARKS on the judged period, case A net:  MADE MONEY = above 0.  GOES TO PAPER = at least +3% a year AND above 0 in case B AND worst fall no deeper
  than 25% AND still above 0 with the single best currency removed.  CONFIRMED = also t of 2 or more. Anything that made money but misses = unproven, stays
  on the work list. Lost money = closed as a book (the map facts stay)."""
import sys, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
EM = {"MX": "MXN", "ZA": "ZAR", "TR": "TRY", "HU": "HUF", "PL": "PLN", "CZ": "CZK", "ID": "IDR", "KR": "KRW", "TH": "THB", "IL": "ILS", "CN": "CNY", "SG": "SGD"}
G10 = {"AU": "AUD", "CA": "CAD", "CH": "CHF", "XM": "EUR", "GB": "GBP", "JP": "JPY", "NO": "NOK", "NZ": "NZD", "SE": "SEK"}; ALL = {**EM, **G10}
SP = {"MX": 4.5, "ZA": 5, "TR": 3, "HU": 6, "PL": 6, "CZ": 11, "ID": 11, "KR": 15, "TH": 6, "IL": 30, "CN": 3, "SG": 3, "NO": 5, "SE": 5}; SP = {k: SP.get(k, 1.5) / 2e4 for k in ALL}
FIN = {"A": (0.013, 0.008), "B": (0.025, 0.010)}
x = pd.read_csv("data_fxmacro/BIS_WS_XRU.csv.gz"); x = x[(x.FREQ == "D") & (x.COLLECTION == "A")]; x["OBS_VALUE"] = pd.to_numeric(x.OBS_VALUE, errors="coerce")
fx = x[x.REF_AREA.isin(ALL)].pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); fx.index = pd.to_datetime(fx.index); fx = fx.ffill(limit=5)
c = pd.read_csv("data_fxmacro/BIS_WS_CBPOL.csv.gz"); c = c[c.FREQ == "D"]; c["OBS_VALUE"] = pd.to_numeric(c.OBS_VALUE, errors="coerce"); r = c.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); r.index = pd.to_datetime(r.index); r = r.ffill()
m = fx.resample("ME").last(); m = m[m.index >= "1999-12-01"]; s = -np.log(m).diff(); rm = r.resample("ME").last().reindex(m.index).ffill(); cols = [k for k in ALL if k in m and k in rm]
gap = rm[cols].sub(rm["US"], axis=0) / 100; ret = (s[cols] + gap.shift(1) / 12).where(gap.shift(1).notna()); ret = ret[ret.index >= "2000-01-31"]; g0 = gap.shift(1).reindex(ret.index)
v = pd.read_csv("data_macro/VIXCLS.csv", index_col=0, parse_dates=True).iloc[:, 0]; v = pd.to_numeric(v, errors="coerce").resample("ME").last(); calm = (v < v.rolling(12).mean()).shift(1).reindex(ret.index)
def book(N, mingap, turkey, case="A", drop=None):
    """Monthly net return of the unswitched book, and each currency's contribution."""
    fe, fm = FIN[case]; out = []; con = []; prev = {}
    for t in ret.index:
        g = g0.loc[t, cols].dropna(); g = g[ret.loc[t, g.index].notna()]; g = g.drop([k for k in (["TR"] if not turkey else []) + ([drop] if drop else []) if k in g.index])
        if len(g) < 2 * N + 2: out.append(np.nan); con.append({}); continue
        lo = list(g.nsmallest(N).index); hi = [k for k in g.nlargest(N).index if g[k] > mingap and k not in lo]
        w = {**{k: 1 / len(hi) for k in hi}, **{k: -1 / N for k in lo}} if hi else {}
        cc = {k: w[k] * ret.loc[t, k] - abs(w[k]) * (fe if k in EM else fm) / 12 - abs(w[k] - prev.get(k, 0)) * SP[k] for k in w}
        for k in prev:
            if k not in w: cc[k] = cc.get(k, 0) - abs(prev[k]) * SP[k]
        out.append(sum(cc.values())); con.append(cc); prev = w
    return pd.Series(out, index=ret.index), pd.DataFrame(con, index=ret.index)
def switched(z):
    idx = z.fillna(0).cumsum(); own = (idx > idx.rolling(10).mean()).shift(1); on = ((calm == True) & (own == True)).reindex(z.index).fillna(False); return z.where(on, 0.0), on
def st(z):
    z = z.dropna(); cu = z.cumsum(); return dict(n=len(z), yr=z.mean() * 1200, t=z.mean() / z.std() * len(z) ** .5 if z.std() > 0 else 0, dd=(cu - cu.cummax()).min() * 100, worst=z.min() * 100, pos=(z > 0).mean() * 100)
def ln(z): a = st(z); return f"{a['yr']:+5.1f}% a year (t {a['t']:+.1f}) | worst fall {a['dd']:+.0f}% | worst month {a['worst']:+.1f}% | months up {a['pos']:.0f}%"
GRID = [(N, mg, tk) for N in (2, 3, 4) for mg in (0.0, 0.03) for tk in (True, False)]
if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"; FIT = lambda z: z[z.index < "2018"]; JUD = lambda z: z[z.index >= "2018"]
    print("currencies with data: " + " ".join(ALL[k] for k in cols) + " | missing: " + " ".join(ALL[k] for k in ALL if k not in cols))
    if mode == "build":
        print("\nBUILD, 2000-2017 only, case A costs (the judged years are not printed here)")
        res = []
        for N, mg, tk in GRID:
            z, _ = book(N, mg, tk); f = FIT(z); a = st(f); zs, _ = switched(z); res.append((a["t"], N, mg, tk)); print(f"  N={N} longs need gap >{mg * 100:.0f} {'with' if tk else 'without'} Turkey: {ln(f)} | 2000-09 {f[f.index < '2010'].mean() * 1200:+5.1f}% 2010-17 {f[f.index >= '2010'].mean() * 1200:+5.1f}% | switched: {ln(FIT(zs))}")
        best = max(res); print(f"\nFROZEN: N={best[1]}, longs need gap >{best[2] * 100:.0f}, {'with' if best[3] else 'without'} Turkey (highest t on 2000-17)"); json.dump(dict(N=best[1], mingap=best[2], turkey=best[3]), open("runs/research/maps/carry_ig_frozen.json", "w"))
    else:
        F = json.load(open("runs/research/maps/carry_ig_frozen.json")); N, mg, tk = F["N"], F["mingap"], F["turkey"]; print(f"\nJUDGED RUN, 2018 - {ret.index[-1]:%b %Y}. Frozen: N={N}, longs need gap >{mg * 100:.0f}, {'with' if tk else 'without'} Turkey")
        for case in ("A", "B"):
            z, con = book(N, mg, tk, case); zs, on = switched(z); j, js = JUD(z), JUD(zs)
            print(f"\n CASE {case}  always held:   {ln(j)}\n         risk switch:   {ln(js)} | in the market {JUD(on).mean():.0%}")
            if case == "A":
                print("   by year, always held: " + ", ".join(f"{y}:{q.sum() * 100:+.0f}" for y, q in j.groupby(j.index.year))); print("   by year, switched:    " + ", ".join(f"{y}:{q.sum() * 100:+.0f}" for y, q in js.groupby(js.index.year)))
                cj = JUD(con); tot = cj.sum().sort_values(); print("   contribution by currency over the period (% of capital, always held): " + ", ".join(f"{ALL[k]} {x * 100:+.0f}" for k, x in tot.items() if abs(x) > 0.002))
                cs = JUD(con.where(on, 0.0)).sum().sort_values(); print("   contribution by currency, switched: " + ", ".join(f"{ALL[k]} {x * 100:+.0f}" for k, x in cs.items() if abs(x) > 0.002))
                bestk = tot.idxmax(); zb, _ = book(N, mg, tk, case, drop=bestk); zbs, _ = switched(zb); print(f"   without the best currency ({ALL[bestk]}): always held {ln(JUD(zb))}\n                                      switched    {ln(JUD(zbs))}")
                print("   EXAMPLE MONTHS (always held):")
                for t in list(j.nlargest(2).index) + list(j.nsmallest(3).index) + list(j.index[-3:]):
                    cc = con.loc[t].dropna(); print(f"     {t:%b %Y} {j[t] * 100:+5.1f}% {'(switch ON)' if on[t] else '(switch off)'} | long " + " ".join(f"{ALL[k]} {x * 100:+.1f}" for k, x in cc.items() if g0.loc[t, k] > g0.loc[t, cc.index].median()) + " | short " + " ".join(f"{ALL[k]} {x * 100:+.1f}" for k, x in cc.items() if g0.loc[t, k] <= g0.loc[t, cc.index].median()))
                pd.DataFrame(dict(always=z, switched=zs, on=on)).to_csv("runs/research/maps/carry_ig_monthly.csv")
        z, _ = book(N, mg, tk); print(f"\n whole history, case A: always held {ln(z)}\n                        switched    {ln(switched(z)[0])}")
        t = ret.index[-1]; g = g0.loc[t, cols].dropna(); g = g.drop("TR") if (not tk and "TR" in g) else g; print(" book now: long " + ", ".join(f"{ALL[k]} ({x * 100:+.1f})" for k, x in g.nlargest(N).items() if x > mg) + " | short " + ", ".join(f"{ALL[k]} ({x * 100:+.1f})" for k, x in g.nsmallest(N).items()) + f" | switch {'ON' if switched(z)[1].iloc[-1] else 'off'}")
