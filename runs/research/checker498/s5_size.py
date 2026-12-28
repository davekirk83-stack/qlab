"""Honest size: 1% of the pot risked per trade, spot only (no leverage): the sum of open positions can never exceed the pot."""
import sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
sys.path.insert(0, '/home/claude/qlab/runs/research/checker498')
from lib498 import *
from lib498 import sim
C = {s: Coin(s) for s in ALL}
DC = pd.DataFrame({s: pd.Series(C[s].dC, index=C[s].T[C[s].ds].normalize()) for s in ALL})   # daily closes
def run(t, start, end='2026-12-01', risk=0.01, slot=None, label=''):
    t = t[(t.et_ >= start) & (t.et_ < end)].copy().reset_index(drop=True)
    ev = sorted([(r.et_, 1, i) for i, r in t.iterrows()] + [(r.xt + pd.Timedelta(minutes=14), 0, i) for i, r in t.iterrows()])   # an exit happens inside its bar, after any entry in that bar
    eq = 1.0; used = 0.0; pos = {}; nopen = []; capped = skipped = 0; frac = []; notional = np.zeros(len(t)); want = np.zeros(len(t))
    for tm, kind, i in ev:
        if kind == 0:
            if i in pos:
                n = pos.pop(i); used -= n; eq += n * t.pct[i] / 100
        else:
            w = risk * eq / t.rp[i]; want[i] = w / eq
            free = eq - used
            cap = free if slot is None else min(free, eq / slot)
            n = min(w, max(cap, 0.0))
            if n < 0.02 * eq: skipped += 1; nopen.append(len(pos)); continue
            if n < w * 0.999: capped += 1
            pos[i] = n; used += n; notional[i] = n; frac.append(n / w); nopen.append(len(pos))
    t['notional'] = notional
    # daily mark-to-market
    days = pd.date_range(pd.Timestamp(start), t.xt.max().normalize(), freq='D')
    real = pd.Series(0.0, index=days); unreal = pd.Series(0.0, index=days)
    for i, r in t.iterrows():
        if r.notional == 0: continue
        xd = r.xt.normalize(); ed = r.et_.normalize()
        real[real.index >= xd] += r.notional * r.pct / 100
        if xd > ed:
            d = pd.date_range(ed, xd - pd.Timedelta(days=1), freq='D')
            px = DC[r.sym].reindex(d).values
            unreal[d] += np.nan_to_num(r.notional * (px / r.E - 1))
    E = 1 + real + unreal; dd = (E / E.cummax() - 1).min(); yrs = len(days) / 365.25
    # concurrency measured on every 15-min step would be the same as at events; time-weighted from daily open count
    oc = pd.Series(0, index=days)
    for i, r in t[t.notional > 0].iterrows(): oc[(oc.index >= r.et_.normalize()) & (oc.index <= r.xt.normalize())] += 1
    exposure = pd.Series(0.0, index=days)
    tk = t[t.notional > 0]
    print(f'  {label:<44} {start[:4]}-26: signals {len(t)}, taken {len(tk)}, skipped (no cash) {skipped}, cut below the 1%-risk size {capped} ({capped/max(len(tk),1)*100:.0f}% of taken); '
          f'wanted size avg {want[want>0].mean()*100:.0f}% of pot, got avg {np.mean(frac)*100:.0f}% of wanted')
    print(f'      open positions (daily): mean {oc.mean():.1f}, 95th pct {oc.quantile(.95):.0f}, max {oc.max()}; final pot x{E.iloc[-1]:.2f} = {((E.iloc[-1])**(1/yrs)-1)*100:+.1f}% a year; worst drawdown {dd*100:.0f}% of pot (daily marked, {str(E[:(E / E.cummax() - 1).idxmin()].idxmax())[:10]} to {str((E / E.cummax() - 1).idxmin())[:10]}); realised-only drawdown {((1+real)/(1+real).cummax()-1).min()*100:.0f}%;'
          f' by year: ' + ' '.join(f"{y} {((g.iloc[-1]/(E[E.index.year < y].iloc[-1] if (E.index.year < y).any() else 1.0))-1)*100:+.0f}%" for y, g in E.groupby(E.index.year)))
    return E
for nm, f in [('OWNER MECHANICS (touch fill, free entry)', 'trades_combined_e2_0.csv'), ('THROUGH 0.05% FILL', 'trades_combined_e2_5.csv'), ('MARKET ENTRY 0.14% each way', 'trades_combined_e1_0.csv')]:
    t = pd.read_csv(HERE + f, parse_dates=['st', 'et_', 'xt'])
    print(f'\n=== {nm} - combined book, ten coins ===')
    for a, b, lab in [('2021-01-01', '2027', '2021-26'), ('2024-01-01', '2027', '2024-26')]:
        g = t[(t.st >= a)]
        w = g[g.pct > 0]; l = g[g.pct <= 0]
        print(f'  {lab} in plain % of position: {len(g)} trades, mean {g.pct.mean():+.2f}% a trade, median {g.pct.median():+.2f}%, winners {len(w)/len(g)*100:.0f}% avg {w.pct.mean():+.1f}%, losers avg {l.pct.mean():+.1f}%, sum {g.pct.sum():+.0f}% (equal money per trade)')
    for start in ['2021-01-01', '2024-01-01']:
        run(t, start, label='1% risk, cash-limited (first come)')
        run(t, start, slot=4, label='1% risk, position <= pot/4')
        run(t, start, slot=10, label='position <= pot/10 (one slot per coin)')
    for syms, lab in [(MAIN, 'main 4 only'), (UNSEEN, 'unseen 6 only')]:
        for start in ['2021-01-01', '2024-01-01']:
            run(t[t.sym.isin(syms)], start, slot=4, label=f'{lab}; 1% risk, position <= pot/4')
