# Check 2: recompute the range state from data cut off at the entry time, for a sample of entries, and compare with the tag from the full run.
import sys; sys.path.insert(0, "runs/research/checker517"); from lib import *
E = pd.read_pickle(f"{OUT}/base_trades.pkl"); rng = np.random.default_rng(517); bad = 0; tot = 0; nl = 0; near = 0
for k in MK:
    h = bars(k); T = E[E.mkt == k].reset_index(drop=True); st_full, closed, cur = range_state(four_hour(h))
    # sample: 45 random entries + up to 20 entries closest after a detection or a break (where a leak would show)
    edges = sorted([r["det"] for r in closed] + [r["end"] for r in closed]); comp = st_full.index
    dist = np.array([min(abs(kk - e) for e in edges) for kk in T.k4.values]); pick = set(rng.choice(len(T), 45, replace=False)) | set(np.argsort(dist)[:20])
    for n_ in sorted(pick):
        r = T.iloc[n_]; ht = h[h.index < r.t]                        # hourly bars that have fully closed by the entry time
        d4 = four_hour(ht); d4 = d4[d4.index + pd.Timedelta(hours=4) <= r.t]   # drop a part-built 4h bar
        st, _, c2 = range_state(d4); s = st.iloc[-1]; tot += 1; nl += bool(s.live); near += dist[n_] <= 1
        same = (bool(s.live) == bool(r.live)) and (not s.live or (abs((s.C - s.RL) / (s.RH - s.RL) - (r.pos if r.side > 0 else 1 - r.pos)) < 1e-9 and abs((s.RH - s.RL) / s.A - r.wid) < 1e-9))
        if not same: bad += 1; print("MISMATCH", k, r.t, "full", r.live, r.pos, r.wid, "cut", s.live, s.RH, s.RL)
    print(k, "done", flush=True)
print(f"entries re-computed from truncated data: {tot}; of them range live {nl}; within one 4h bar of a detection/break {near}; mismatches {bad}")
# how the tag is timed: entry time minus completion time of the 4h bar used
allk = []
for k in MK:
    h = bars(k); T = E[E.mkt == k]; st, _, _ = range_state(four_hour(h)); lag = (pd.DatetimeIndex(T.t) - st.index[T.k4.values]).total_seconds() / 3600; allk.append(lag)
lag = np.concatenate(allk); print("hours between the 4h bar's completion and the entry: min %.0f, median %.0f, max %.0f; negative: %d" % (lag.min(), np.median(lag), lag.max(), (lag < 0).sum()))
