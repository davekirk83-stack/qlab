"""Doc 459 (26 Dec 2026): the monthly commodity-index roll (business days 5-9). RULES FIXED BEFORE THE RUN.
Mechanism: GSCI/BCOM-tracking funds (hundreds of billions) must sell the front futures contract and buy the next over a published
5-day window each month (5th-9th business day), price-insensitive. Mou (2011) found the front-running shows in the front/next
SPREAD; whether the OUTRIGHT front price is pushed down is untested here. Direction fixed from the mechanism:
LEG 1 = SHORT the front contract from the close of business day 4 to the close of business day 9 (the 5 roll-window sessions).
LEG 2 = LONG from the close of day 9 to the close of day 14 (price pressure released). Business day = trading row in the data file.
Data: data_commod daily Yahoo continuous front futures (WTI 2000, BRENT 2007, NATGAS 2000, HEATOIL 2000, GASOLINE 2000, to Dec 2026).
In these files the front contract does not expire inside days 5-14 for the four oils (they expire ~day 14-17 or month end), but
CL/BRENT expiry can fall near day 14: legs ending day 14 skip any month where a one-day move above 12% sits on the last row (roll artefact).
Cost: 8bp round trip per leg (IG oil/gas spread assumed; not checked against live quotes) + 1.9bp/night financing on the short? no: spread-bet
financing is charged on longs and paid on shorts at IG's rate; ignored for 5 nights as <1bp.
TRAIN = windows ending 2000-2012, TEST = 2013-2026.  Benchmark: the same 5-session return over every start position 1..20 of the month.
M1 (money): leg net mean >0 on pooled 5 markets in TRAIN and TEST, n>=100 windows, >0 without the 5 best windows, and positive on >=3 of 5 markets.
M2 (beyond luck): window rank among the 20 start positions (by net advantage) in the best 2, on pooled TEST, and monthly-block t>=2."""
import numpy as np, pandas as pd, math, os
D = os.path.join(os.path.dirname(__file__), '..', '..', 'data_commod')
COST = 0.0008
def load(n):
    d = pd.read_csv(f'{D}/{n}.csv', parse_dates=['Date']).dropna(subset=['Close']).sort_values('Date')
    d = d[d.Close > 0]; d['ym'] = d.Date.dt.to_period('M'); d['bd'] = d.groupby('ym').cumcount() + 1
    return d.reset_index(drop=True)
def windows(d, a, b):
    """return list of (end date, simple return close[a-1 bday] -> close[b bday])"""
    out = []
    for ym, g in d.groupby('ym'):
        g = g.set_index('bd')
        if a - 1 in g.index and b in g.index and g.index.max() >= b + 0:
            r0, r1 = g.loc[a - 1, 'Close'], g.loc[b, 'Close']; days = (g.loc[b, 'Date'] - g.loc[a - 1, 'Date']).days
            if days > 9: continue
            ret = r1 / r0 - 1
            if abs(g['Close'].pct_change().loc[a:b]).max() > 0.12: continue
            out.append((g.loc[b, 'Date'], ret))
    return pd.DataFrame(out, columns=['end', 'ret'])
def stat(x, sign):
    n = len(x); net = sign * x - COST
    return n, net.mean() * 1e4, (net > 0).mean()
if __name__ == '__main__':
    mk = ['WTI', 'BRENT', 'NATGAS', 'HEATOIL', 'GASOLINE']; split = pd.Timestamp('2013-01-01')
    D_ = {m: load(m) for m in mk}
    for leg, (a, b, sign) in {'LEG1 short d5-9': (5, 9, -1), 'LEG2 long d10-14': (10, 14, +1)}.items():
        print('\n====', leg)
        allw = []
        for m in mk:
            w = windows(D_[m], a, b); w['m'] = m; allw.append(w)
            tr, te = w[w.end < split], w[w.end >= split]
            print(f'{m:9s} n={len(w):3d} gross mean={sign*w.ret.mean()*1e4:+6.1f}bp | TRAIN n={len(tr)} net {stat(tr.ret,sign)[1]:+6.1f}bp | TEST n={len(te)} net {stat(te.ret,sign)[1]:+6.1f}bp | hit {stat(w.ret,sign)[2]*100:.0f}%')
        W = pd.concat(allw); tr, te = W[W.end < split], W[W.end >= split]
        n, mu, hit = stat(W.ret, sign); print(f'POOLED n={n} net {mu:+.1f}bp hit {hit*100:.0f}% | TRAIN {stat(tr.ret,sign)[1]:+.1f}bp (n {len(tr)}) | TEST {stat(te.ret,sign)[1]:+.1f}bp (n {len(te)})')
        net = sign * W.ret - COST; ex5 = net.sort_values().iloc[:-5].mean() * 1e4
        print(f'ex 5 best windows: {ex5:+.1f}bp ; markets positive: {sum(1 for m in mk if stat(W[W.m==m].ret,sign)[1]>0)}/5')
        m_ = W.groupby(W.end.dt.to_period("M")).apply(lambda g: (sign * g.ret - COST).mean())
        print(f'monthly-block t = {m_.mean()/(m_.std(ddof=1)/math.sqrt(len(m_))):.2f} (months {len(m_)})')
        # benchmark: every start position 1..20, 5-session windows, pooled TEST net advantage (sign applied)
        rk = {}
        for s in range(1, 21):
            ws = []
            for m in mk:
                w = windows(D_[m], s + 1, s + 5); w = w[w.end >= split]; ws.append(sign * w.ret.mean() - COST)
            rk[s] = np.mean(ws) * 1e4
        order = sorted(rk, key=lambda k: -rk[k]); a_pos = a - 1
        print('TEST pooled net by start position (sessions s..s+4, start=a-1.. index): ' + ' '.join(f'{k}:{rk[k]:+.0f}' for k in rk))
        print(f'rank of the registered window (start position {a-1+1}... ) = ', order.index(a) + 1 if a in order else 'n/a', 'of 20')
