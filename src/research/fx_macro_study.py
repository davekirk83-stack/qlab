"""Doc 398 - currencies on higher time frames and macro drivers. DK 20 Dec 12:00 (Barbados): "I also think some currency trades should be approached on higher
time frames or based on previous historical patterns based on dollar strength or interest rates etc"; 12:19: "Do the study and look online".
SEARCHED FIRST (standing rule). Published rules, all monthly, none of them ours:
 - Lustig, Roussanov, Verdelhan, "Countercyclical currency risk premia" (NBER w16427): the DOLLAR CARRY trade - when the average foreign short rate is above
   the US rate hold every foreign currency against the dollar, otherwise hold the dollar against all of them. 1983-2010: 5.6% a year, Sharpe 0.66 after spreads.
 - Ang and Chen, "Yield curve predictors of foreign exchange returns" (1975-2009, no costs): rank currencies on the short-rate gap (carry, Sharpe 0.67) and on
   the CHANGE in rates (Sharpe 0.44-0.55); long top third, short bottom third.
 - Chernov, Dahlquist, Lochstoer, "An anatomy of currency strategies" (NBER w32900, 1985-2023): on the ten major currencies carry and the dollar trade have earned
   little since the 2008 crisis, momentum flattened about 2000; value Sharpe 0.49. So the fair question is what still works AFTER the papers' samples.
DATA (free, Bank for International Settlements bulk files, data_fxmacro/): daily US-dollar exchange rates and daily central-bank policy rates for AUD, CAD, CHF,
 EUR (German mark before 1999), GBP, JPY, NOK, NZD, SEK; monthly real effective exchange rates (narrow basket, from 1964). Month-end values. Sample from 1976.
RETURN of holding a foreign currency against the dollar for a month = its spot move + (its policy rate - the US policy rate)/12. A currency joins when both its
 exchange rate and policy rate exist. Lines (each scaled to one unit of gross exposure):
 L1 DOLLAR CARRY: sign(average foreign rate - US rate) x equal-weight basket of all nine.
 L2 CARRY RANK: long the three highest-rate currencies, short the three lowest (two and two when fewer than eight are available).
 L3 RATE CHANGE: same ranking on the one-month change in the rate gap (L3b, shown only: three-month change).
 L4 TREND: each currency on the sign of its own past 12-month return including interest (L4b, shown only: 3-month).
 L5 DOLLAR REGIME: the whole basket long or short on whether the basket's cumulative return index is above its 10-month average.
 L6 VALUE: long the three whose real effective rate has fallen most over five years, short the three whose has risen most.
 L7 (shown only) equal mix of L1, L2, L4, L6.
COST as IG would charge it (fixed before the run): 1.0% a year of gross exposure for financing (IG's 0.8% admin on the overnight roll plus a margin; the interest
 gap itself is received or paid through the roll and is in the return), and 2 basis points per unit of turnover for the spread. GROSS is printed beside NET.
PERIODS: IN = Jan 1976 - Dec 2009 (inside the papers' samples). OUT = Jan 2010 - Nov 2026 (after them), halves 2010-17 and 2018-26. Last three years shown.
PASS (to independent rebuild, then a paper/demo record at IG's real overnight charge; nothing live, DK decides): NET positive in OUT and in both OUT halves,
 and monthly t in OUT above 2. "Made money but unproven" (NET positive in OUT, t under 2) goes to testing, not closed. Six lines counted, so one pass in six is
 weaker than it looks. Money first. Not final until independently rebuilt.
ALSO (description, no pass mark): what the dollar basket did after runs of 7 or more consecutive weekly rises - the present position, DK's "previous
 historical patterns based on dollar strength"."""
import numpy as np, pandas as pd
CUR = {"AU": "AUD", "CA": "CAD", "CH": "CHF", "DE": "EUR", "GB": "GBP", "JP": "JPY", "NO": "NOK", "NZ": "NZD", "SE": "SEK"}
FIN = 0.01 / 12; TC = 0.0002
def load():
    x = pd.read_csv("data_fxmacro/BIS_WS_XRU.csv.gz"); x = x[(x.FREQ == "D") & (x.COLLECTION == "A")]; x["OBS_VALUE"] = pd.to_numeric(x.OBS_VALUE, errors="coerce")
    fx = x[x.REF_AREA.isin(CUR)].pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); fx.index = pd.to_datetime(fx.index)   # local currency per dollar
    c = pd.read_csv("data_fxmacro/BIS_WS_CBPOL.csv.gz"); c = c[c.FREQ == "D"]; c["OBS_VALUE"] = pd.to_numeric(c.OBS_VALUE, errors="coerce")
    r = c.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); r.index = pd.to_datetime(r.index); r = r.ffill(limit=40)
    r["DE"] = r["DE"].where(r.index < "1999-01-01", r["XM"]) if "XM" in r else r["DE"]
    e = pd.read_csv("data_fxmacro/BIS_WS_EER.csv.gz"); e = e[(e.EER_TYPE == "R") & (e.EER_BASKET == "N")]; e["OBS_VALUE"] = pd.to_numeric(e.OBS_VALUE, errors="coerce")
    q = e.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE"); q.index = pd.to_datetime(q.index) + pd.offsets.MonthEnd(0)
    if "XM" in q: q["DE"] = q["XM"].where(q["XM"].notna(), q.get("DE"))
    return fx.ffill(limit=5), r, q
def month(fx, r, q):
    m = fx.resample("ME").last(); s = -np.log(m).diff()                      # foreign currency's move against the dollar
    rm = r.resample("ME").last(); gap = rm[list(CUR)].sub(rm["US"], axis=0) / 100.0
    ok = m[list(CUR)].notna() & gap.notna()
    ret = (s[list(CUR)] + gap.shift(1) / 12).where(ok & ok.shift(1))          # return over month t, known positions at t-1
    return ret.loc["1975":], gap.loc["1975":], q[list(CUR)].reindex(ret.index).loc["1975":], ok.loc["1975":]
def rank_w(sig, ok):
    w = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
    for t in sig.index:
        v = sig.loc[t][ok.loc[t]].dropna()
        if len(v) < 4: continue
        k = 3 if len(v) >= 8 else 2 if len(v) >= 5 else 1; o = v.sort_values()
        w.loc[t, o.index[-k:]] = 0.5 / k; w.loc[t, o.index[:k]] = -0.5 / k
    return w
def lines(ret, gap, q, ok):
    W = {}; n = ok.sum(axis=1).replace(0, np.nan); eq = ok.astype(float).div(n, axis=0).fillna(0.0)
    W["L1 dollar carry"] = eq.mul(np.sign(gap.where(ok).mean(axis=1)).fillna(0.0), axis=0)
    W["L2 carry rank"] = rank_w(gap, ok)
    W["L3 rate change 1m"] = rank_w(gap.diff(1), ok); W["L3b rate change 3m*"] = rank_w(gap.diff(3), ok)
    cum = ret.fillna(0).cumsum()
    for nm, k in (("L4 trend 12m", 12), ("L4b trend 3m*", 3)):
        sg = np.sign(cum - cum.shift(k)).where(ok & ret.notna().rolling(k).sum().eq(k)).fillna(0.0); W[nm] = sg.div(sg.abs().sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    b = (ret * eq).sum(axis=1).cumsum(); W["L5 dollar regime"] = eq.mul(np.sign(b - b.rolling(10).mean()).fillna(0.0), axis=0)
    W["L6 value"] = rank_w(-(np.log(q) - np.log(q.shift(60))), ok)
    out = {}
    for nm, w in W.items():
        pos = w.shift(1).fillna(0.0); gross = (pos * ret).sum(axis=1); cost = pos.abs().sum(axis=1) * FIN + (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1) * TC
        out[nm] = pd.DataFrame({"gross": gross, "net": gross - cost})
    mix = ["L1 dollar carry", "L2 carry rank", "L4 trend 12m", "L6 value"]; out["L7 mix*"] = sum(out[k] for k in mix) / len(mix)
    return out
def stat(x):
    x = x.dropna(); a = 12 * x.mean(); sd = x.std() * np.sqrt(12); eq = x.cumsum(); return a, (a / sd if sd > 0 else 0), x.mean() / x.std() * np.sqrt(len(x)) if x.std() > 0 else 0, (eq - eq.cummax()).min()
if __name__ == "__main__":
    fx, r, q = load(); ret, gap, qq, ok = month(fx, r, q); R = lines(ret, gap, qq, ok)
    print("currencies available by decade:", {y: int(ok.loc[str(y)].iloc[0].sum()) for y in (1976, 1986, 1996, 2006, 2016, 2026) if str(y) in ok.index.year.astype(str)})
    P = {"IN 1976-2009": ("1976", "2009"), "OUT 2010-26": ("2010", "2026"), "2010-17": ("2010", "2017"), "2018-26": ("2018", "2026"), "last 3y": ("2023-12", "2026")}
    rows = []
    for nm, d in R.items():
        print(f"\n{nm}")
        for pn, (a, b) in P.items():
            g = stat(d.gross.loc[a:b]); n = stat(d.net.loc[a:b]); print(f"   {pn:13s} gross {100*g[0]:+5.1f}%/yr  NET {100*n[0]:+5.1f}%/yr  Sharpe {n[1]:+.2f}  t {n[2]:+.2f}  worst stretch {100*n[3]:+.0f}%"); rows.append((nm, pn, g[0], n[0], n[1], n[2], n[3]))
        o = stat(d.net.loc["2010":"2026"]); h1 = stat(d.net.loc["2010":"2017"]); h2 = stat(d.net.loc["2018":"2026"])
        if "*" not in nm: print("   PASS:", o[0] > 0 and h1[0] > 0 and h2[0] > 0 and o[2] > 2, "| made money OUT:", o[0] > 0)
    pd.DataFrame(rows, columns=["line", "period", "gross_yr", "net_yr", "sharpe", "t", "worst"]).to_csv("runs/research/fx_macro_study.csv", index=False)
    pd.concat({k: v.net for k, v in R.items()}, axis=1).to_csv("runs/research/fx_macro_study_monthly.csv")
    # dollar strength analogue: weekly equal-weight dollar index (dollar against the nine), runs of 7+ straight weekly rises
    w = np.log(fx[list(CUR)]).resample("W-FRI").last().diff().mean(axis=1).loc["1976":]; up = (w > 0).astype(int); run = up.groupby((up == 0).cumsum()).cumsum()
    ev = run[(run == 7)].index; print(f"\nDOLLAR UP 7 WEEKS RUNNING (equal-weight against nine): {len(ev)} cases since 1976; dates {[str(d.date()) for d in ev]}")
    cw = w.cumsum()
    for h in (4, 13, 26, 52):
        f = pd.Series({d: cw.shift(-h).get(d, np.nan) - cw.get(d) for d in ev}).dropna(); allf = (cw.shift(-h) - cw).dropna()
        print(f"   next {h:2d} weeks: dollar {100*f.mean():+.2f}% on average, up in {int((f>0).sum())} of {len(f)}; any week since 1976 {100*allf.mean():+.2f}%, up {100*(allf>0).mean():.0f}%; since 2000 cases {int((f.index>='2000').sum())}: {100*f[f.index>='2000'].mean():+.2f}%")
