import sys; sys.dont_write_bytecode = True
from lib import *
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
EV = pd.read_csv(ROOT + "runs/research/geo_first_hours/event_times.csv", parse_dates=["first_headline_utc"])
D = {n: load(n) for n in ("US crude", "Brent", "Gold")}
def ret(name, Ta, Tb, stale=900):
    t, o, h, l, c = D[name]; pa, ja = px_at(t, c, Ta, stale); pb, jb = px_at(t, c, Tb, stale)
    return (pb / pa - 1) * 1e4 if (ja >= 0 and jb > ja) else np.nan
# ---------- 2b hindsight: biggest 15-minute move within +/-3h
print("2b. HINDSIGHT - start minute of the largest 15-min absolute move within +/-3h of the stated time (minutes relative to stated time; size in bp and in multiples of the median |15-min move| over the previous 5 days)")
rows = []
for _, e in EV.iterrows():
    T = ep(e.first_headline_utc); r = dict(event=e.event[:34], conf=e.confidence, T=e.first_headline_utc)
    for name in ("US crude", "Gold"):
        t, o, h, l, c = D[name]
        a = np.searchsorted(t, T - 3 * 3600); b = np.searchsorted(t, T + 3 * 3600)
        if b - a < 60: r[name + "_off"] = np.nan; continue
        best = (0, None, 0)
        for i in range(a, b):
            j = np.searchsorted(t, t[i] + 900, side="right") - 1
            if j <= i or t[j] - t[i] < 600: continue
            if t[i] - t[i - 1] > 300: base = o[i]   # first bar after a gap: use its open
            else: base = c[i - 1]
            m = (c[j] / base - 1) * 1e4
            if abs(m) > abs(best[0]): best = (m, t[i], 0)
        # usual 15-min abs move, previous 5 days
        a5 = np.searchsorted(t, T - 5 * 86400 - 3 * 3600); seg = c[a5:a]; u = np.median(np.abs(seg[15:] / seg[:-15] - 1)) * 1e4 if len(seg) > 500 else np.nan
        r[name + "_off"] = (best[1] - T) / 60 if best[1] else np.nan; r[name + "_bp"] = round(best[0], 0); r[name + "_x"] = round(abs(best[0]) / u, 1) if u else np.nan
        # how much had oil already moved in the hour before the stated time, and the 15 min before
        r[name + "_pre60"] = round(ret(name, T - 3600, T - 60, 1800), 0); r[name + "_pre15"] = round(ret(name, T - 900, T - 60, 1800), 0)
    rows.append(r)
H = pd.DataFrame(rows); print(H.to_string(index=False)); H.to_csv(HERE + "hindsight_peaks.csv", index=False)
for lab, X in (("all", H), ("high/medium", H[H.conf != "low"]), ("low", H[H.conf == "low"])):
    oc = X["US crude_off"].dropna(); go = X["Gold_off"].dropna()
    print(f" {lab}: oil peak offset median {oc.median():+.0f} min, median |offset| {oc.abs().median():.0f}, within +/-30 min {(oc.abs()<=30).mean():.0%}, peak before stated time {(oc<-15).mean():.0%} | gold median {go.median():+.0f}, |offset| {go.abs().median():.0f}, within 30 {(go.abs()<=30).mean():.0%}")
    print(f"      oil move in the 60 min BEFORE stated time: mean {X['US crude_pre60'].mean():+.1f} median {X['US crude_pre60'].median():+.1f}; 15 min before: mean {X['US crude_pre15'].mean():+.1f}; gold 60 min before: mean {X['Gold_pre60'].mean():+.1f} median {X['Gold_pre60'].median():+.1f}")
# ---------- 3 placebo
print("\n3. PLACEBO for F2 (buy T+15, sell T+240 at the same UTC clock time on other days)")
rng = np.random.default_rng(539)
evdates = set(pd.to_datetime(EV.first_headline_utc).dt.normalize())
for name in ("US crude", "Brent"):
    for a_, b_ in ((15, 240), (60, 240)):
        act = []; cands_y = []; cands_w = []; before = {k: [] for k in (1, 2, 3, 5)}; allday = []
        for _, e in EV.iterrows():
            T0 = e.first_headline_utc; r0 = ret(name, ep(T0) + a_ * 60, ep(T0) + b_ * 60)
            if np.isnan(r0): continue
            act.append(r0); cy = []; cw = []
            for d in pd.date_range(f"{T0.year}-01-01", f"{T0.year}-12-31"):
                if d.normalize() in evdates: continue
                Td = ep(d + (T0 - T0.normalize())); rr = ret(name, Td + a_ * 60, Td + b_ * 60)
                if np.isnan(rr): continue
                if d.dayofweek == T0.dayofweek:
                    cy.append(rr)
                if abs((d - T0.normalize()).days) <= 45: cw.append(rr)
            cands_y.append(np.array(cy)); cands_w.append(np.array(cw))
            k = 0; d = T0
            while k < 5:
                d = d - pd.Timedelta(days=1)
                rr = ret(name, ep(d) + a_ * 60, ep(d) + b_ * 60)
                if np.isnan(rr): 
                    if (T0 - d).days > 12: break
                    continue
                k += 1
                if k in before: before[k].append(rr)
        act = np.array(act); 
        for lab, C in (("same year, same weekday", cands_y), ("within +/-45 days, any weekday", cands_w)):
            sims = np.array([np.mean([rng.choice(c) for c in C]) for _ in range(2000)]); simmed = np.array([np.median([rng.choice(c) for c in C]) for _ in range(2000)]); simwin = np.array([np.mean([rng.choice(c) > 0 for c in C]) for _ in range(2000)])
            pool = np.concatenate(C)
            print(f" {name:8s} +{a_}->+{b_}: actual mean {act.mean():+.1f} median {np.median(act):+.1f} won {(act>0).mean():.0%} n {len(act)} | placebo [{lab}] mean of means {sims.mean():+.1f} sd {sims.std():.1f} 95th {np.percentile(sims,95):+.1f} 99th {np.percentile(sims,99):+.1f}; share of placebo sets >= actual mean {(sims>=act.mean()).mean():.4f}; >= actual median {(simmed>=np.median(act)).mean():.4f}; >= actual win share {(simwin>=(act>0).mean()).mean():.4f} | pool mean {pool.mean():+.2f} sd {pool.std():.0f} (avg {np.mean([len(c) for c in C]):.0f} candidates/event)")
        print(f"   same clock time on the trading days BEFORE each event: " + " | ".join(f"day -{k}: {np.mean(v):+.1f} (median {np.median(v):+.1f}, won {(np.array(v)>0).mean():.0%}, n {len(v)})" for k, v in before.items()))
