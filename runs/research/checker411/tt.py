import numpy as np, pandas as pd, sys
from common import *

def spx_state(n=200, local=True):
    s = load('SPX', local)
    return (s.close < s.close.rolling(n).mean()).where(s.close.rolling(n).mean().notna())

def tt_trades(name, local=True, wd=0, strict_next=False, down=True):
    d = load(name, local); c = d.close
    dow = d.index.dayofweek
    rows = []
    v = c.values; idx = d.index
    sma200 = c.rolling(200).mean().values
    lr = np.log(c).diff()
    vol20 = lr.rolling(20).std(); volmed = vol20.rolling(250).median()
    vh = (vol20 > volmed).where(volmed.notna()).values
    for i in range(1, len(d) - 1):
        if dow[i] != wd: continue
        if down and not v[i] < v[i - 1]: continue
        if (not down) and not v[i] > v[i-1]: continue
        nights = (idx[i + 1] - idx[i]).days
        if strict_next and nights != 1: continue
        rows.append((name, idx[i], idx[i + 1], net(v[i], v[i + 1], nights), nights,
                     vh[i - 1], vh[i], (v[i-1] < sma200[i-1]) if sma200[i-1] == sma200[i-1] else np.nan,
                     (v[i] < sma200[i]) if sma200[i] == sma200[i] else np.nan, v[i]/v[i-1]-1))
    return pd.DataFrame(rows, columns=['mkt', 'entry', 'exit', 'ret', 'nights', 'vh_prev', 'vh_now', 'own_below_prev', 'own_below_now', 'monret'])

def attach_spx(tr, n=200, local=True, lag='prev'):
    st = spx_state(n, local).dropna().astype(bool)
    k = st.index.searchsorted(tr.entry.values, side='left' if lag in ('prev', 'prev2') else 'right') - 1
    if lag == 'prev2': k = k - 1
    out = np.where(k >= 0, st.values[np.clip(k, 0, None)].astype(float), np.nan)
    return out

def build(local=True, wd=0, strict_next=False, down=True):
    t = pd.concat([tt_trades(n, local, wd, strict_next, down) for n in NAMES], ignore_index=True)
    t['spx_below'] = attach_spx(t, 200, local)
    return t
US = ['SPX', 'NDX']
if __name__ == '__main__':
    for local in (False, True):
        for strict in (False, True):
            t = build(local, 0, strict)
            print('--- local dates=%s, strict Tuesday-next-day=%s' % (local, strict))
            for lab, sub in (('all16', t), ('SPX+NDX', t[t.mkt.isin(US)])):
                print(stats(sub, label='TT unfiltered ' + lab))
                print(stats(sub[sub.spx_below == 1], label='B1 below ' + lab))
                print(stats(sub[sub.spx_below == 0], label='   above ' + lab))
                print(stats(sub[sub.vh_prev == 1], label='B2 vol high ' + lab))
                print(stats(sub[sub.vh_prev == 0], label='   vol low ' + lab))
                print(stats(sub[(sub.vh_prev == 1) & (sub.spx_below == 1)], label='B1+B2 ' + lab))
