"""Doc 292: fixed pass marks for admitting a strategy (DK 29 Nov 21:18 "happy to try the fixed pass marks provided that they are
achievable and not just doomed to fail"). Set BEFORE testing; calibrated so the edges we know are real pass and known failures fail.
Input: daily returns (fraction of equity) at REAL IG costs (spread per market + funding; measured slippage once fills exist).
  G1 profit      net annual return > 0 at real costs
  G2 hold-out    the last 30% of the period has Sharpe >= 0.5 x the first 70% (and > 0)
  G3 stability   >= 65% of rolling 12-month windows positive
  G4 evidence    t-stat >= 2.0 + 0.15 x log2(variants tried for this idea, from the register). Measured on monthly sums, or per trade
                 when the strategy averages under 4 trades a month (monthly sums are mostly empty months for those; calibration 29 Nov:
                 S3 and the overnight trade, both published long-standing edges, failed the monthly version only for that reason).
                 An idea that misses G4 but is confirmed on an independent market or period (logged in the register) passes G4.
  G5 sample      >= 100 trades
A strategy is admitted to DEMO only if all five pass; the promotion rule (2 weeks, 20+ trades inside range) then decides live."""
import math, numpy as np, pandas as pd
def evaluate(r: pd.Series, n_trades: int, n_variants: int = 1, trade_returns=None, confirmed_elsewhere=False):
    r = r.fillna(0.0); r = r[r.index.dayofweek < 5]
    yrs = (r.index[-1] - r.index[0]).days / 365.25; ann = (1 + r).prod() ** (1 / yrs) - 1
    k = int(len(r) * 0.7); a, b = r[:k], r[k:]
    sh = lambda x: x.mean() / x.std() * math.sqrt(252) if x.std() > 0 else 0.0
    roll = r.rolling(252).sum().dropna(); stab = float((roll > 0).mean()) if len(roll) else 0.0
    mo = r.groupby(r.index.to_period("M")).sum(); t = mo.mean() / mo.std() * math.sqrt(len(mo)) if mo.std() > 0 else 0.0
    t_need = 2.0 + 0.15 * math.log2(max(n_variants, 1))
    per_month = n_trades / max(len(mo), 1)
    if per_month < 4 and trade_returns is not None and len(trade_returns) > 2:
        tr = pd.Series(trade_returns); t = tr.mean() / tr.std() * math.sqrt(len(tr))
    g = dict(G1_profit=ann > 0, G2_holdout=(sh(b) > 0) and (sh(b) >= 0.5 * sh(a)), G3_stability=stab >= 0.65, G4_evidence=(t >= t_need) or (confirmed_elsewhere and t >= 2.0), G5_sample=n_trades >= 100)
    return dict(passed=all(g.values()), **g, annual=round(ann, 4), sharpe=round(sh(r), 2), sharpe_in=round(sh(a), 2), sharpe_out=round(sh(b), 2),
                windows_pos=round(stab, 2), t_month=round(t, 2), t_needed=round(t_need, 2), trades=n_trades, variants=n_variants)
