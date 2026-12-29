"""Check 4: the 5x exposure cap with Score at 0.02 (daily books' open notional from the live-pot replay ledger, as checker 527 used)."""
import pandas as pd, numpy as np, json
PX, POT = 27900.0, 401.70
L = pd.read_csv("runs/research/daily_books_ledger_livepot_2019_2026.csv", parse_dates=["closed", "entered"]); L["notional"] = L["size"] * L.entry
days = pd.bdate_range("2019-01-02", "2026-12-24"); pnl = L.groupby("closed").pnl_gbp.sum().reindex(days).fillna(0); pot = 500 + pnl.cumsum().shift(1).fillna(0)
on = pd.Series(0.0, index=days)
for _, r in L.iterrows(): on[(days > r.entered) & (days <= r.closed)] += r.notional
ratio = on / pot; lot = 0.01 * PX / POT
print(f"one minimum lot = {0.01*PX:.0f} = {lot:.2f}x the pot ({POT}); 5x = {5*POT:.0f}. Daily books open notional / pot: median {ratio.median():.2f}x, 95th {ratio.quantile(.95):.2f}x, 99th {ratio.quantile(.99):.2f}x, max {ratio.max():.2f}x")
def cap(size, room_x):   # ig_book.cap in pot multiples
    room = room_x * POT
    if room <= 0: return 0.0
    s = min(size, round(room / PX, 2)); return s if (s >= 0.01 and s >= 0.25 * size) else 0.0
for others, lab in ((0, "daily books only"), (1, "+ coil open (0.01)"), (2, "+ coil and noise open (0.01 each)")):
    out = {}
    for sz in (0.01, 0.02):
        got = np.array([cap(sz, 5 - r - others * lot) for r in ratio.values]); out[sz] = (np.mean(got == 0), np.mean((got > 0) & (got < sz)))
    print(f"  {lab:34s}: Score 0.01 refused {out[0.01][0]:.2%} of days | Score 0.02 refused {out[0.02][0]:.2%}, cut to 0.01 {out[0.02][1]:.2%}")
# crowding out: another book's 0.01 entry while Score is open
for sc in (0.01, 0.02):
    r1 = np.mean([cap(0.01, 5 - r - sc / 0.01 * lot) == 0 for r in ratio.values]); r2 = np.mean([cap(0.01, 5 - r - sc / 0.01 * lot - lot) == 0 for r in ratio.values])
    print(f"  while Score holds {sc:.2f}: a 0.01 entry by coil/noise/daily is refused on {r1:.2%} of days (with one more 0.01 intraday lot already open {r2:.2%})")
S = pd.read_csv("runs/ig_live/score_trades.csv", parse_dates=["opened", "closed"]); mins = (S.closed - S.opened).dt.total_seconds().sum() / 60
print(f"  Score is in a position {mins:.0f} min over 10 sessions = {mins/(10*385):.0%} of its trading window (avg {mins/len(S):.0f} min a trade), so the crowding applies to about that share of the time")
try:
    st = json.load(open("runs/ig_daily_live/state.json")); pos = st.get("pos", []); print("  daily live positions now:", [(p.get("book"), p.get("mkt", p.get("market")), p.get("size"), p.get("entry_ig")) for p in pos], "notional", round(sum(p.get("size", 0) * (p.get("entry_ig") or 0) for p in pos), 0))
except Exception as e: print("daily state:", e)
print(f"  total with Score 0.02 + coil 0.01 + noise 0.01 open: {4*lot:.2f}x of 5x (today, at 1 lot: {3*lot:.2f}x); intraday three alone never reach the cap")
print(f"  margin: IG US Tech 100 at 5% -> 0.02 x {PX:.0f} x 5% = {0.02*PX*0.05:.2f} pounds (0.01: {0.01*PX*0.05:.2f}); account 395")
