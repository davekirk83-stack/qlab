from common import *
q = load_alpaca("QQQ"); s = load_alpaca("SPY"); print("QQQ", q.index[0], q.index[-1], len(q)); print("SPY", s.index[0], s.index[-1], len(s))
for sym in ("USATECHIDXUSD", "USA500IDXUSD", "USA30IDXUSD", "DEUIDXEUR"):
    d = load_dukas(sym); print(sym, d.index[0], d.index[-1], len(d))
    # timezone sanity: mean abs 1m return by NY minute, top 3 minutes
    r = (d.close / d.open - 1).abs(); m = d.index.hour * 60 + d.index.minute; p = r.groupby(m).mean().sort_values(ascending=False).head(4)
    print("  most volatile NY minutes:", [(f"{k//60:02d}:{k%60:02d}", round(v * 1e4, 1)) for k, v in p.items()])
    cnt = pd.Series(1, index=d.index).groupby([d.index.year]).sum(); print("  bars/yr", cnt.to_dict())
    hh = pd.Series(1, index=d.index).groupby(d.index.hour).sum(); print("  bars by NY hour", hh.to_dict())
n = load_nq5(); print("NQ5", n.index[0], n.index[-1], len(n))
r = (n.close / n.open - 1).abs(); m = n.index.hour * 60 + n.index.minute; p = r.groupby(m).mean().sort_values(ascending=False).head(4)
print("  most volatile NY 5m:", [(f"{k//60:02d}:{k%60:02d}", round(v * 1e4, 1)) for k, v in p.items()])
print("  bars by NY hour", pd.Series(1, index=n.index).groupby(n.index.hour).sum().to_dict())
print("  bars by weekday", pd.Series(1, index=n.index).groupby(n.index.weekday).sum().to_dict())
print("  bars/yr", pd.Series(1, index=n.index).groupby(n.index.year).sum().to_dict())
# DST weeks: UK/US mismatch weeks (mid-March, late Oct/early Nov). In those weeks 03:00 NY != 08:00 London. Check vol at 03:00 vs 04:00 NY
for nm, d in (("NQ5", n),):
    r = (d.high / d.low - 1); dd = d.index.normalize().tz_localize(None)
    mis = pd.Series(False, index=d.index)
    lon = d.index.tz_convert("Europe/London"); off = (d.index.hour - lon.hour) % 24
    print("  NY-London hour offset counts:", pd.Series(off).value_counts().to_dict())
    for o_ in sorted(set(off)):
        x = r[off == o_]; mm = (x.index.hour * 60 + x.index.minute); g = x.groupby(mm).mean()
        print(f"   offset {o_}: mean 5m range bp at 02:00 {g.get(120,np.nan)*1e4:.1f} 03:00 {g.get(180,np.nan)*1e4:.1f} 04:00 {g.get(240,np.nan)*1e4:.1f} 09:30 {g.get(570,np.nan)*1e4:.1f} 18:00 {g.get(1080,np.nan)*1e4:.1f} 19:00 {g.get(1140,np.nan)*1e4:.1f} 20:00 {g.get(1200,np.nan)*1e4:.1f}")
# Sunday opens and 17:00 break
x = n[(n.index.weekday == 6)]; print("  Sunday first bar times:", pd.Series(x.groupby(x.index.date).apply(lambda g: g.index[0].strftime('%H:%M'))).value_counts().head(5).to_dict())
x = n[(n.index.weekday < 4)]; print("  Mon-Thu bars in 17:00-17:55:", int(((x.index.hour == 17)).sum()), " in 16:00-16:55:", int((x.index.hour == 16).sum()))
x = n[(n.index.weekday == 4)]; print("  Friday last bar times:", pd.Series(x.groupby(x.index.date).apply(lambda g: g.index[-1].strftime('%H:%M'))).value_counts().head(5).to_dict())
# compare NQ5 vs dukas tech close at same time
t = load_dukas("USATECHIDXUSD"); t5 = t.close.resample("5min", label="left", closed="left").last(); j = pd.concat([n.close.rename("nq"), t5.rename("dk")], axis=1).dropna()
print("  NQ5 vs Dukas tech 5m close: n", len(j), "median ratio", (j.nq / j.dk).median(), "corr of 5m returns", j.nq.pct_change().corr(j.dk.pct_change()))
print("  by year ratio", (j.nq / j.dk).groupby(j.index.year).median().round(4).to_dict())
