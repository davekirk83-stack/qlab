"""Checker 516 - independent re-implementation (does not import the owner's code)."""
import numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
R = "/home/claude/qlab/"
EM = ["MX", "ZA", "TR", "HU", "PL", "CZ", "ID", "KR", "TH", "IL", "CN"]
MAJ = ["AU", "CA", "CH", "XM", "GB", "JP", "NO", "NZ", "SE"]
EXTRA = ["BR", "IN", "CO", "CL"]
NAME = dict(MX="MXN", ZA="ZAR", TR="TRY", HU="HUF", PL="PLN", CZ="CZK", ID="IDR", KR="KRW", TH="THB", IL="ILS", CN="CNY", AU="AUD", CA="CAD", CH="CHF",
            XM="EUR", GB="GBP", JP="JPY", NO="NOK", NZ="NZD", SE="SEK", BR="BRL", IN="INR", CO="COP", CL="CLP")
SPREAD_BP = dict(MX=4.5, ZA=5, TR=3, HU=6, PL=6, CZ=11, ID=11, KR=15, TH=6, IL=30, CN=3, NO=5, SE=5, BR=10, IN=10, CO=10, CL=10)  # full spread, bp
HALF = {k: SPREAD_BP.get(k, 1.5) / 2 / 1e4 for k in NAME}
FIN = {"A": (0.013, 0.008), "B": (0.025, 0.010)}


def load(ffill_fx=True):
    x = pd.read_csv(R + "data_fxmacro/BIS_WS_XRU.csv.gz", low_memory=False)
    x = x[(x.FREQ == "D") & (x.COLLECTION == "A") & x.REF_AREA.isin(list(NAME))]
    x["v"] = pd.to_numeric(x.OBS_VALUE, errors="coerce")
    fxd = x.pivot(index="TIME_PERIOD", columns="REF_AREA", values="v"); fxd.index = pd.to_datetime(fxd.index); fxd = fxd.sort_index()
    c = pd.read_csv(R + "data_fxmacro/BIS_WS_CBPOL.csv.gz", low_memory=False); c = c[c.FREQ == "D"]
    c["v"] = pd.to_numeric(c.OBS_VALUE, errors="coerce")
    rd = c.pivot(index="TIME_PERIOD", columns="REF_AREA", values="v"); rd.index = pd.to_datetime(rd.index); rd = rd.sort_index()
    v = pd.read_csv(R + "data_macro/VIXCLS.csv"); v.index = pd.to_datetime(v.iloc[:, 0]); vd = pd.to_numeric(v.iloc[:, 1], errors="coerce").dropna()
    return fxd, rd, vd


def monthly(fxd, rd, ffill_fx=True, rate_stale_days=None, start="1999-12"):
    """Month-end panel. FX: last quote of the calendar month (owner: ffill 5 days first - immaterial for a month-end 'last').
    Rates: last value on or before month-end (optionally refused if older than rate_stale_days)."""
    f = fxd.ffill(limit=5) if ffill_fx else fxd
    m = f.groupby(f.index.to_period("M")).last()
    if rate_stale_days is None:
        r = rd.ffill().groupby(rd.index.to_period("M")).last()
    else:
        full = rd.reindex(pd.date_range(rd.index[0], rd.index[-1])).ffill(limit=rate_stale_days); r = full.groupby(full.index.to_period("M")).last()
    r = r.reindex(m.index).ffill() if rate_stale_days is None else r.reindex(m.index)
    m = m[m.index >= start]; r = r.reindex(m.index)
    return m, r


class Panel:
    def __init__(self, ffill_fx=True, rate_stale_days=None):
        self.fxd, self.rd, self.vd = load()
        self.m, self.r = monthly(self.fxd, self.rd, ffill_fx, rate_stale_days)
        self.spot = -np.log(self.m).diff()                         # gain of the local currency against the dollar
        cols = [k for k in NAME if k in self.m and k in self.r]
        self.gap = self.r[cols].sub(self.r["US"], axis=0) / 100      # at month-end
        self.g0 = self.gap.shift(1)                                  # known at the month-end BEFORE the month traded
        self.ret = (self.spot[cols] + self.g0 / 12).where(self.g0.notna())
        idx = self.ret.index[self.ret.index >= "2000-01"]
        self.ret, self.g0, self.spot = self.ret.loc[idx], self.g0.loc[idx], self.spot.loc[idx, cols]
        self.vm = self.vd.groupby(self.vd.index.to_period("M")).last()
        self.idx = idx

    def calm(self, k=12):
        return (self.vm < self.vm.rolling(k).mean()).shift(1).reindex(self.idx)


def book(P, uni, N=2, mingap=0.03, case="A", drop=(), capgap=None, spread_mult=1.0, fin=None, carry_override=None, extra_fin=None, tie="first"):
    """Unswitched book. Returns net series, gross series, contribution frame (net), weights frame.
    capgap: {ccy: cap} caps the carry EARNED on that currency (rank unchanged). carry_override: DataFrame of alternative lagged gaps for the carry earned.
    extra_fin: {ccy: extra annual haircut}."""
    fe, fm = fin if fin is not None else FIN[case]
    net, gross, con, W = [], [], [], []; prev = {}
    for t in P.idx:
        g = P.g0.loc[t, [k for k in uni if k in P.g0.columns and k not in drop]].dropna()
        g = g[P.ret.loc[t, g.index].notna()]
        if len(g) < 2 * N + 2:
            net.append(np.nan); gross.append(np.nan); con.append({}); W.append({}); continue
        if tie == "last": g = g.iloc[::-1]          # exact ties in the rate gap are broken by list order; "last" reverses that order
        a = g.sort_values(kind="mergesort"); d = g.sort_values(ascending=False, kind="mergesort")
        lo = list(a.index[:N]); hi = [k for k in d.index[:N] if g[k] > mingap and k not in lo]
        w = {}
        if hi:
            for k in hi: w[k] = 1.0 / len(hi)
            for k in lo: w[k] = -1.0 / N
        cc = {}; gr = 0.0
        for k, wk in w.items():
            carry = P.g0.loc[t, k]
            if carry_override is not None and k in carry_override.columns and pd.notna(carry_override.loc[t, k]): carry = carry_override.loc[t, k]
            if capgap and k in capgap: carry = min(carry, capgap[k])
            r = P.spot.loc[t, k] + carry / 12
            h = (fe if k in EM + EXTRA else fm) + ((extra_fin or {}).get(k, 0.0))
            gr += wk * r
            cc[k] = wk * r - abs(wk) * h / 12 - abs(wk - prev.get(k, 0.0)) * HALF[k] * spread_mult
        for k in prev:
            if k not in w: cc[k] = cc.get(k, 0.0) - abs(prev[k]) * HALF[k] * spread_mult
        net.append(sum(cc.values())); gross.append(gr); con.append(cc); W.append(w); prev = w
    return (pd.Series(net, index=P.idx), pd.Series(gross, index=P.idx), pd.DataFrame(con, index=P.idx), pd.DataFrame(W, index=P.idx).fillna(0.0))


def switch(P, z, kv=12, ko=10, use_v=True, use_o=True):
    cum = z.fillna(0).cumsum()
    own = (cum > cum.rolling(ko).mean()).shift(1)
    on = pd.Series(True, index=z.index)
    if use_v: on &= (P.calm(kv) == True)
    if use_o: on &= (own == True)
    return on.fillna(False)


def flip_cost(W, on, spread_mult=1.0):
    """Spread paid by the SWITCHED book: weight changes of the position actually held (owner charges only the unswitched book's changes)."""
    Wh = W.mul(on.astype(float), axis=0); d = Wh.diff().abs(); d.iloc[0] = Wh.iloc[0].abs()
    h = pd.Series({k: HALF[k] for k in W.columns})
    return (d * h * spread_mult).sum(axis=1)


def st(z):
    z = z.dropna(); cu = z.cumsum(); sd = z.std()
    dd = (cu - cu.cummax()).min(); dd = min(dd, cu.min(), 0)
    return dict(n=len(z), yr=z.mean() * 1200, t=(z.mean() / sd * len(z) ** .5 if sd > 0 else 0), dd=dd * 100, worst=z.min() * 100, up=(z > 0).mean() * 100,
                rdd=(z.mean() * 1200 / abs(dd * 100) if dd < 0 else np.nan))


def ln(z):
    a = st(z); return f"{a['yr']:+5.1f}%/yr t {a['t']:+.1f} | worst fall {a['dd']:+5.1f}% | worst month {a['worst']:+5.1f}% | ret/fall {a['rdd']:.2f}"
