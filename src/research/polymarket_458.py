"""Doc 458 (26 Dec 2026): favourite-longshot bias on resolved Polymarket binary markets. RULES FIXED BEFORE THE RUN.
Mechanism: people overpay for cheap long-shot contracts (lottery preference) and the other side of the book earns;
published for Polymarket/Kalshi (docs 395). Direction fixed from that: P1 = sell the long shot (buy NO) when YES is 2-10c;
P2 = buy the heavy favourite (buy YES) when YES is 90-98c.  Hold to resolution.
Entry: last daily bucket at or before (endDate - H days), H=30 primary, 7 secondary. Require a bucket within 1.5 days of that
target, entry before closedTime, and price strictly inside 2c-98c at entry (market not already decided).
Cost: pay 1.0c over the price (taker half spread), no exit cost (held to resolution); sensitivity 0c and 2c; platform fees ignored
(33% of markets have fees enabled, covered by the 2c sensitivity).
TRAIN = endDate before 2025-10-01, TEST = on/after.  Primary universe: top-1750 by volume (all >= $5M); CONFIRM universe:
volume $200k-$5M (pulled separately, never looked at when these rules were written).
M1 (made money): n>=100 trades, mean net >0 in TRAIN and TEST, and still >0 after dropping the 5 worst trades.
M2 (beyond luck): event-clustered t>=2 overall, and the CONFIRM universe has mean net >0 in the same direction.
Also reported: calibration table all buckets, equal-stake max drawdown in stake units, worst 5 trades."""
import json, os, sys, math
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(__file__), '..', '..', 'data_poly')
def load(fn):
    m = pd.read_csv(f'{D}/{fn}')
    m['end'] = pd.to_datetime(m['end'], utc=True, errors='coerce'); m['closed'] = pd.to_datetime(m['closed'], utc=True, errors='coerce')
    return m.dropna(subset=['end'])
def entry_price(cid, endts, H, closedts):
    fn = f'{D}/hist/{cid}.json'
    if not os.path.exists(fn): return None
    h = json.load(open(fn))
    if len(h) < 3: return None
    ts = np.array([x[0] for x in h]); px = np.array([x[1] for x in h])
    tgt = endts - H * 86400
    i = np.searchsorted(ts, tgt, side='right') - 1
    if i < 1 or tgt - ts[i] > 1.5 * 86400: return None
    if not pd.isna(closedts) and ts[i] >= closedts: return None
    return float(px[i]), int(ts[i])
def build(m, H):
    out = []
    for r in m.itertuples():
        e = entry_price(r.cid, r.end.timestamp(), H, r.closed.timestamp() if not pd.isna(r.closed) else float('nan'))
        if e is None: continue
        p, t = e
        if p < 0.02 or p > 0.98: continue
        out.append(dict(cid=r.cid, event=r.event, neg=r.neg, p=p, t=t, yes=r.yes, end=r.end))
    return pd.DataFrame(out)
def trades(df, rule, c):
    if rule == 'P1': s = df[(df.p >= 0.02) & (df.p <= 0.10)].copy(); cost = (1 - s.p) + c; pay = 1 - s.yes
    else: s = df[(df.p >= 0.90) & (df.p <= 0.98)].copy(); cost = s.p + c; pay = s.yes
    s['ret'] = pay / cost - 1; s['pl'] = pay - cost; return s
def tclust(s):
    g = s.groupby('event')['ret'].mean() if s['event'].nunique() > 1 else s['ret']
    return g.mean() / (g.std(ddof=1) / math.sqrt(len(g))) if len(g) > 2 and g.std(ddof=1) > 0 else float('nan')
def mdd(s):
    cum = s.sort_values('t')['pl'].cumsum().values
    return float((np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()) if len(cum) else 0.0
def report(df, tag, H):
    split = pd.Timestamp('2025-10-01', tz='UTC'); print(f'\n=== {tag}  H={H}d  usable markets {len(df)}')
    bins = [0.02, .1, .2, .3, .4, .5, .6, .7, .8, .9, .98]
    df = df.copy(); df['b'] = pd.cut(df.p, bins, include_lowest=True)
    cal = df.groupby('b', observed=True).agg(n=('p', 'size'), price=('p', 'mean'), won=('yes', 'mean')); cal['gap'] = cal.won - cal.price
    print(cal.round(3).to_string())
    for rule in ['P1', 'P2']:
        for c in [0.01, 0.0, 0.02]:
            s = trades(df, rule, c)
            if not len(s): continue
            tr, te = s[s.end < split], s[s.end >= split]
            w5 = s.sort_values('ret').iloc[5:]
            line = f'{rule} c={c:.2f} n={len(s)} mean={s.ret.mean()*100:+.2f}% EV/contract={s.pl.mean()*100:+.2f}c win={((s.pl>0).mean())*100:.0f}% | TRAIN n={len(tr)} {tr.ret.mean()*100:+.2f}% TEST n={len(te)} {te.ret.mean()*100:+.2f}% | ex5worst {w5.ret.mean()*100:+.2f}% | clustered t={tclust(s):.2f} | maxDD={mdd(s):.1f} stakes'
            print(line)
            if c == 0.01:
                print('   worst5 ret:', [round(x, 2) for x in s.sort_values('ret').ret.head(5)], ' neg-risk share', round(s.neg.mean(), 2))
                for k, g in s.groupby(s.end.dt.year): print(f'   {k}: n={len(g)} mean={g.ret.mean()*100:+.2f}%')
if __name__ == '__main__':
    for fn, tag in [('markets.csv', 'PRIMARY top-volume'), ('markets_confirm.csv', 'CONFIRM 200k-5M')]:
        if not os.path.exists(f'{D}/{fn}'): continue
        m = load(fn)
        for H in [30, 7]: report(build(m, H), tag, H)
