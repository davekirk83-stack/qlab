import pandas as pd, numpy as np
o = pd.read_csv("runs/gex/gex_daily.csv"); o = o[o.sym == "_SPX"].reset_index(drop=True); o["date"] = pd.to_datetime(o.date)
q = pd.read_csv("runs/gex/squeezemetrics_dix.csv", parse_dates=["date"])
print("own S&P rows", len(o), "valid (abs>=1)", (o.net_gex_bn.abs() >= 1).sum(), "| SM rows", len(q), q.date.min().date(), q.date.max().date(), "dupes", q.date.duplicated().sum(), "sorted", q.date.is_monotonic_increasing, "nan gex", q.gex.isna().sum())
s = q[q.date >= "2026-11-20"]; print("SM since 20 Nov: sessions", len(s), "negative", (s.gex < 0).sum(), "| since 23 Nov:", (s.date >= "2026-11-23").sum(), "neg", (s[s.date >= "2026-11-23"].gex < 0).sum())
print("SM history negative share", round((q.gex < 0).mean(), 4), "n", len(q))
# A. match on the S&P close: own rows whose spot equals SM's close of day D (recorder ran after D's close, before the next session)
for filt in (0.0, 1.0):
    v = o[o.net_gex_bn.abs() >= filt] if filt else o
    rows = []
    for _, r in q[q.date >= "2026-11-20"].iterrows():
        m = v[(v.spot.sub(r.price).abs() < 0.011) & (v.date >= r.date) & (v.date <= r.date + pd.Timedelta(days=4))]
        if len(m): rows.append((r.date.date(), r.price, round(r.gex / 1e9, 2), list(m.net_gex_bn), m.net_gex_bn.iloc[-1]))
    t = pd.DataFrame(rows, columns=["sm_date", "close", "sm_bn", "own_all", "own_last"])
    on = t.own_last < 0; sn = t.sm_bn < 0
    print(f"\nA. matched on close, own filter abs>={filt}: days {len(t)}, own neg {on.sum()}, SM neg {sn.sum()}, same sign {(on == sn).sum()}, own-neg/SM-pos {(on & ~sn).sum()}, own-pos/SM-neg {(~on & sn).sum()}")
    print(t.assign(flag=np.where(on == sn, "", np.where(on, "OWN- SM+", "OWN+ SM-"))).to_string(index=False))
    # any-row variant
    anyneg = t.own_all.apply(lambda x: x[0] < 0)
    print("   using the FIRST matching own row instead of the last: own neg", anyneg.sum(), "same", (anyneg == sn).sum())
# B. what the gate would have answered at each US open (decision view): own = last valid row dated before T, or dated T with spot == previous close
days = list(q.date[q.date >= "2026-11-23"]); v = o[o.net_gex_bn.abs() >= 1.0]; rows = []
for T in days:
    prev = q[q.date < T].iloc[-1]
    vv = v[(v.date < T) | ((v.date == T) & (v.spot.sub(prev.price).abs() < 0.011))]
    if not len(vv): continue
    last = vv.iloc[-1]; age = (T - last.date).days
    own = bool(last.net_gex_bn < 0) if age <= 5 else None
    p2 = q[q.date < prev.date].iloc[-1]
    rows.append((T.date(), last.date.date(), last.net_gex_bn, own, prev.date.date(), round(prev.gex / 1e9, 2), bool(prev.gex < 0), bool(p2.gex < 0)))
b = pd.DataFrame(rows, columns=["T", "own_row", "own_bn", "own_neg", "sm_row", "sm_bn", "sm_neg(T-1)", "sm_neg(T-2)"])
print("\nB. gate at the US open of T (own recorder as live read it, v SqueezeMetrics T-1 and T-2):")
print(b.to_string(index=False))
print("days", len(b), "own neg", (b.own_neg == True).sum(), "SM(T-1) neg", b["sm_neg(T-1)"].sum(), "SM(T-2) neg", b["sm_neg(T-2)"].sum(), "own-neg & SM(T-1)-pos", ((b.own_neg == True) & ~b["sm_neg(T-1)"]).sum(), "own-pos & SM-neg", ((b.own_neg == False) & b["sm_neg(T-1)"]).sum())
b.to_csv("runs/research/checker549/gate_by_day.csv", index=False)
