import sys; sys.dont_write_bytecode = True
sys.path.insert(0, "/home/claude/qlab/runs/research/checker516")
from lib import *
P = Panel(); IG = EM + MAJ
F = lambda z: z[z.index < "2018-01"]; J = lambda z: z[z.index >= "2018-01"]
print("=== CHECK 1: reproduction ===")
print("panel months", P.idx[0], "-", P.idx[-1], len(P.idx), "| last FX quote", P.fxd.index[-1].date(), "| last VIX", P.vd.index[-1].date())
res = []
for N in (2, 3, 4):
    for mg in (0.0, 0.03):
        for tk in (True, False):
            z, g, con, W = book(P, IG, N, mg, drop=() if tk else ("TR",)); on = switch(P, z); zs = z.where(on, 0.0)
            a = st(F(z)); res.append((a["t"], N, mg, tk))
            print(f" N={N} gap>{mg*100:.0f} {'with   ' if tk else 'without'} TR: {ln(F(z))} | switched {ln(F(zs))}")
res.sort(reverse=True); print(" ranking by t (2000-17):", [(round(a, 3), b, c, d) for a, b, c, d in res[:4]])
own = pd.read_csv(R + "runs/research/maps/carry_ig_monthly.csv", index_col=0, parse_dates=True)
for case in "AB":
    z, g, con, W = book(P, IG, 2, 0.03, case=case); on = switch(P, z); zs = z.where(on, 0.0)
    print(f" JUDGED case {case} always: {ln(J(z))} | n {len(J(z))}\n        switched: {ln(J(zs))} | in market {J(on).mean():.0%} ({int(J(on).sum())} months)")
    if case == "A":
        zo = own["always"].values; print("  max abs diff v owner monthly csv: always", np.nanmax(np.abs(z.values - zo)), "switched", np.nanmax(np.abs(zs.values - own["switched"].values)), "on mismatches", int((on.values != own["on"].values).sum()))
        tot = J(con).sum().sort_values(); best = tot.idxmax()
        zb, _, _, _ = book(P, IG, 2, 0.03, drop=(best,)); onb = switch(P, zb)
        print(f"  without best ({NAME[best]}): always {ln(J(zb))} | switched {ln(J(zb.where(onb, 0.0)))}")
        # without-best measured two more ways
        cs = J(con.where(on, 0.0)).sum().sort_values(); bs = cs.idxmax()
        print(f"  best currency in the SWITCHED book: {NAME[bs]} {cs[bs]*100:+.1f}")
        print(f"  without best, but keeping the ORIGINAL switch dates: switched {ln(J(zb.where(on, 0.0)))}")
print("\n=== CHECK 2: timing ===")
z, g, con, W = book(P, IG); on = switch(P, z); zs = z.where(on, 0.0)
# (a) rank known before month: recompute from daily data strictly as-of prior month-end
bad = 0
for t in P.idx[P.idx >= "2018-01"]:
    pe = (t - 1).to_timestamp(how="end").normalize()
    r_asof = P.rd[P.rd.index <= pe].ffill().iloc[-1]; gg = (r_asof[IG] - r_asof["US"]) / 100
    if not np.allclose(gg.reindex(IG).values, P.g0.loc[t, IG].values, equal_nan=True): bad += 1
print(" months where lagged gap != gap from daily data strictly on/before prior month-end:", bad)
# (b) VIX and own-trend states from scratch as of prior month-end
cal2 = [];
for t in P.idx:
    pe = (t - 1).to_timestamp(how="end").normalize(); vv = P.vd[P.vd.index <= pe]; me = vv.groupby(vv.index.to_period("M")).last()
    cal2.append(bool(me.iloc[-1] < me.iloc[-12:].mean()) if len(me) >= 12 and me.index[-1] == t - 1 else False)
cal2 = pd.Series(cal2, index=P.idx); print(" VIX state mismatches v as-of rebuild:", int((cal2 != (P.calm() == True)).sum()))
own2 = []; cum = z.fillna(0).cumsum()
for i, t in enumerate(P.idx):
    h = cum.iloc[:i]; own2.append(bool(h.iloc[-1] > h.iloc[-10:].mean()) if len(h) >= 10 else False)
on2 = cal2 & pd.Series(own2, index=P.idx); print(" switch mismatches v as-of rebuild:", int((on2 != on).sum()))
# (c) partial month
print(" Dec 2026: last FX quote", P.fxd.index[-1].date(), "=> PARTIAL month. Dec-2026 always", round(z.iloc[-1] * 100, 2), "switched", round(zs.iloc[-1] * 100, 2), "on", bool(on.iloc[-1]))
print("  judged to Nov 2026 only: always", ln(J(z)[:-1]), "| switched", ln(J(zs)[:-1]))
# (d) staleness of inputs
last = P.rd[IG + ["US"]].apply(lambda s: s.dropna().index[-1].date()); print(" last policy-rate obs per country (stale ones matter):", {k: str(v) for k, v in last.items() if str(v) < "2026-12-15"})
# gaps in policy-rate daily series: longest run between observations since 2000
gaps = {}
for k in IG + ["US"]:
    s = P.rd[k].dropna(); s = s[s.index >= "1999-06"]; d = s.index.to_series().diff().dt.days.max(); gaps[k] = int(d)
print(" longest gap (days) between policy-rate observations since mid-1999:", {k: v for k, v in gaps.items() if v > 7})
print(" first policy-rate obs:", {k: str(P.rd[k].dropna().index[0].date()) for k in IG if str(P.rd[k].dropna().index[0].date()) > "1999-12-31"})
# FX: how often is the month-end 'last' a forward-filled value, and how many business days before calendar month-end is the last real quote
raw = P.fxd[IG]; lastreal = raw.apply(lambda s: s.dropna().groupby(s.dropna().index.to_period("M")).apply(lambda q: q.index[-1]))
lag = lastreal.apply(lambda col: pd.Series([(p.to_timestamp(how="end").normalize() - d).days if pd.notna(d) else np.nan for p, d in col.items()], index=col.index))
lag = lag[(lag.index >= "2000-01") & (lag.index <= "2026-11")]; print(" FX: months where last real quote is >4 calendar days before month-end, by ccy:", {k: int(v) for k, v in (lag > 4).sum().items() if v > 0})
# different quote dates across currencies at the same month-end (asynchrony)
print(" FX: share of ccy-months whose last real quote date differs from the modal date that month:", round(float((lastreal.loc['2000-01':'2026-11'].apply(lambda r: (r != r.mode().iloc[0]).mean(), axis=1)).mean()), 4))
# (e) no FX ffill, stale-rate limits
for nm, kw in (("no FX ffill", dict(ffill_fx=False)), ("rates refused if >45 days stale", dict(rate_stale_days=45)), ("rates refused if >100 days stale", dict(rate_stale_days=100))):
    P2 = Panel(**kw); z2, _, _, _ = book(P2, IG); on2 = switch(P2, z2); print(f" {nm}: always {ln(J(z2))} | switched {ln(J(z2.where(on2, 0.0)))}")
# (f) one-day execution delay: rank at month-end, deal at next day's fix -> month return measured first-quote-to-first-quote
f = P.fxd.ffill(limit=5); first = f.groupby(f.index.to_period("M")).first()
sp2 = -np.log(first.shift(-1) / first)   # month t: first quote of t -> first quote of t+1
P3 = Panel(); P3.spot = sp2.reindex(P3.idx)[P3.spot.columns]; P3.ret = (P3.spot + P3.g0 / 12).where(P3.g0.notna())
z3, _, _, _ = book(P3, IG); on3 = switch(P3, z3); print(f" dealt one fix later (first-of-month to first-of-month): always {ln(J(z3).dropna())} | switched {ln(J(z3.where(on3, 0.0)).dropna())}")
# (g) switch spread: owner charges only unswitched book's weight changes
fc = flip_cost(W, on); zs_f = (z + (flip_cost(W, pd.Series(True, index=on.index)) )).where(on, 0.0) - fc
print(f" switched with spread charged on what is actually dealt (incl. entering/leaving on flips): {ln(J(zs_f))} | flips in judged: {int((J(on).astype(int).diff().abs() > 0).sum())}")
z.to_frame("always").assign(switched=zs, on=on).to_csv("/home/claude/qlab/runs/research/checker516/monthly_own.csv")
