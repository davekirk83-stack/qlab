"""Independent checker 494: multi-timeframe market-structure entry. Own code from the rule text.
All logic is written for LONGS in 'x' coordinates. Shorts = same engine on x = -price
(high=-low, low=-high); percentages use abs(x)."""
import numpy as np, pandas as pd

D = '/home/claude/qlab/data_binance/'
COST = 0.0014


def load15(sym='BTCUSDT'):
    if sym == 'BTCUSDT':
        d = pd.read_csv(D + 'BTCUSDT_15m_taker.csv.gz', index_col=0, parse_dates=True)
        return d[['open', 'high', 'low', 'close']]
    return resample(load5(sym), '15min')


def load5(sym):
    d = pd.read_csv(D + sym + '_5m.csv.gz')
    d.index = pd.to_datetime(d.t.round().astype('int64'), unit='ms')
    d = d.rename(columns=dict(o='open', h='high', l='low', c='close'))[['open', 'high', 'low', 'close']]
    return d[~d.index.duplicated()].sort_index()


def resample(d, rule):
    r = d.resample(rule, label='left', closed='left').agg(dict(open='first', high='max', low='min', close='last'))
    return r.dropna()


def flip(d):
    return pd.DataFrame(dict(open=-d.open, high=-d.low, low=-d.high, close=-d.close), index=d.index)


def swings(h, l, n):
    """n-bar swings (k=(n-1)//2 each side). Returns bool arrays is_sh, is_sl at the swing bar.
    Swing high: strictly above the k bars before, >= the k bars after."""
    k = (n - 1) // 2
    N = len(h)
    sh = np.ones(N, bool); sl = np.ones(N, bool)
    for d in range(1, k + 1):
        sh[d:] &= h[d:] > h[:-d]; sh[:d] = False
        sh[:-d] &= h[:-d] >= h[d:]; sh[-d:] = False
        sl[d:] &= l[d:] < l[:-d]; sl[:d] = False
        sl[:-d] &= l[:-d] <= l[d:]; sl[-d:] = False
    return sh, sl, k


def last_known(is_sw, lvl, k):
    """For each bar j: level and index of the most recent swing whose k right-hand bars
    have all CLOSED before bar j opens (swing index i <= j-k-1)."""
    N = len(lvl)
    idx = np.where(is_sw, np.arange(N), -1)
    idx = np.maximum.accumulate(idx)
    out = np.full(N, -1)
    out[k + 1:] = idx[:N - k - 1]
    L = np.where(out >= 0, lvl[np.maximum(out, 0)], np.nan)
    return L, out


def htf_state(d, rule, mode='swing', n=5, ema=50):
    """Higher-timeframe table indexed by HTF bar close time (the moment the info is usable):
    bull flag, last known swing high, last known swing low."""
    H = resample(d, rule)
    hh, ll, cc = H.high.values, H.low.values, H.close.values
    sh, sl, k = swings(hh, ll, n)
    M = len(H)
    bull = np.zeros(M, bool); bear = np.zeros(M, bool)
    SH = np.full(M, np.nan); SL = np.full(M, np.nan)
    h1 = h2 = l1 = l2 = np.nan
    for m in range(M):
        i = m - k                       # swing at i is confirmed when bar m (=i+k) closes
        if i >= 0:
            if sh[i]: h2, h1 = h1, hh[i]
            if sl[i]: l2, l1 = l1, ll[i]
        SH[m] = h1; SL[m] = l1
        bull[m] = (h1 > h2) and (l1 > l2)
        bear[m] = (h1 < h2) and (l1 < l2)
    if mode == 'ema':
        e = pd.Series(cc).ewm(span=ema, adjust=False).mean().values
        bull = cc > e; bull[:ema] = False
        bear = cc < e; bear[:ema] = False
    close_t = H.index + pd.Timedelta(rule)
    return pd.DataFrame(dict(bull=bull, bear=bear, SH=SH, SL=SL), index=close_t)


def align(ht, times):
    """index into ht of the last HTF bar closed at or before each time (-1 if none)."""
    return np.searchsorted(ht.index.values, times.values, side='right') - 1


def atr(d, n=14):
    pc = d.close.shift(1)
    tr = np.maximum(d.high - d.low, np.maximum((d.high - pc).abs(), (d.low - pc).abs()))
    return tr.ewm(alpha=1 / n, adjust=False).mean().values


def run(d, tfmin=15, swing_n=5, bias_rule='4h', bias_mode='swing', bias_side='bull',
        entry='E2', tgtR=2.0, tgt_mode='R', stop_mode='pct', sh_mode='latest',
        lower_half=False, session=None, min_risk=0.004, max_risk=0.05,
        fillbar_target=False, bias_all=False):
    """Returns DataFrame of trades (x coordinates). See RESULT.txt for the rule reading."""
    o = d.open.values; h = d.high.values; l = d.low.values; c = d.close.values
    N = len(d)
    T = d.index
    step = pd.Timedelta(minutes=tfmin)
    n24 = 24 * 60 // tfmin; n6 = 6 * 60 // tfmin; n7 = 7 * 24 * 60 // tfmin
    sh, sl, k = swings(h, l, swing_n)
    SHl, SHi = last_known(sh, h, k)
    SLl, SLi = last_known(sl, l, k)
    ht = htf_state(d, bias_rule, bias_mode)
    io = align(ht, T); ic = align(ht, T + step)
    col = ht[bias_side].values
    b_open = np.where(io >= 0, col[np.maximum(io, 0)], False)
    b_close = np.where(ic >= 0, col[np.maximum(ic, 0)], False)
    if bias_all:
        b_open[:] = True; b_close[:] = True
    hSH = np.where(ic >= 0, ht.SH.values[np.maximum(ic, 0)], np.nan)
    hSL = np.where(ic >= 0, ht.SL.values[np.maximum(ic, 0)], np.nan)
    A = atr(d) if stop_mode == 'atr' else None
    hr = T.hour.values
    sess = np.ones(N, bool) if session is None else ((hr >= session[0]) & (hr < session[1]))
    # python lists are faster in a pure-python loop
    o_, h_, l_, c_ = o.tolist(), h.tolist(), l.tolist(), c.tolist()
    SHl_, SHi_, SLl_ = SHl.tolist(), SHi.tolist(), SLl.tolist()
    bo_, bc_ = b_open.tolist(), b_close.tolist()
    E1 = entry == 'E1'
    out = []
    nsig = nskip_risk = ncancel = nexp = nskip_tgt = 0
    state = 0
    pb_start = 0; pb_low = 0.0
    for j in range(swing_n + 2, N):
        lj = l_[j]
        if state == 3:
            oj = o_[j]
            ex = None
            if oj <= stop: ex = (oj, 0)
            elif lj <= stop: ex = (stop, 0)
            elif h_[j] >= tgt: ex = (max(tgt, oj), 1)
            elif j - ent_j >= n7: ex = (c_[j], 2)
            if ex is not None:
                out.append((sig_j, ent_j, j, ent, stop, tgt, ex[0], ex[1], pb_start, sig_sh, sig_pbl, sig_lvl))
                state = 0
            continue
        if state == 2:
            if j - sig_j > n6:
                nexp += 1; state = 0
            elif lj <= lim:
                ent = lim if o_[j] >= lim else o_[j]
                ent_j = j
                if lj <= stop:
                    out.append((sig_j, ent_j, j, ent, stop, tgt, min(stop, o_[j]) if o_[j] < stop else stop, 0, pb_start, sig_sh, sig_pbl, sig_lvl))
                    state = 0
                elif fillbar_target and c_[j] >= tgt:
                    out.append((sig_j, ent_j, j, ent, stop, tgt, tgt, 1, pb_start, sig_sh, sig_pbl, sig_lvl))
                    state = 0
                else:
                    state = 3
                continue
            elif lj < sig_pbl:
                ncancel += 1; state = 0
            else:
                continue
        if state == 0:
            s = SLl_[j]
            if bo_[j] and s == s and lj < s:
                state = 1; pb_start = j; pb_low = lj
        if state == 1:
            if lj < pb_low: pb_low = lj
            if j - pb_start > n24 or not bc_[j]:
                state = 0; continue
            H = SHl_[j]
            if H != H: continue
            if sh_mode == 'inpb' and SHi_[j] < pb_start: continue      # must be a lower high formed inside the pullback
            if sh_mode == 'above' and H <= pb_low: continue           # level must at least sit above the pullback low
            cj = c_[j]
            if cj > H:
                state = 0
                if not sess[j]: continue
                nsig += 1
                e = cj if E1 else H
                if stop_mode == 'pct': st = pb_low - 0.001 * abs(pb_low)
                else: st = pb_low - A[j]
                risk = e - st
                if risk <= 0 or risk / abs(e) < min_risk or risk / abs(e) > max_risk:
                    nskip_risk += 1; continue
                if lower_half:
                    mid = 0.5 * (hSH[j] + hSL[j])
                    if not (pb_low <= mid): nskip_tgt += 1; continue
                if tgt_mode == 'R': tg = e + tgtR * risk
                else:
                    tg = hSH[j]
                    if not (tg - e >= risk): nskip_tgt += 1; continue
                stop = st; tgt = tg; sig_j = j; sig_sh = SHi_[j]; sig_pbl = pb_low; sig_lvl = H
                if E1:
                    ent = e; ent_j = j; state = 3
                else:
                    lim = H; state = 2
    cols = ['sig', 'ej', 'xj', 'entry', 'stop', 'tgt', 'exit', 'etype', 'pb_start', 'sh_idx', 'pb_low', 'level']
    t = pd.DataFrame(out, columns=cols)
    if len(t) == 0:
        t['Rg'] = []; t['Rn'] = []; t['et'] = []
        return t
    risk = t.entry - t.stop
    t['riskpct'] = risk / t.entry.abs()
    t['Rg'] = (t.exit - t.entry) / risk
    cin = COST * t.entry.abs() if E1 else 0.0
    cout = np.where(t.etype == 1, 0.0, COST * t.exit.abs())
    t['Rn'] = t.Rg - (cin + cout) / risk
    t['et'] = T[t.ej.values]
    t['st'] = T[t.sig.values]
    t['xt'] = T[t.xj.values]
    t.attrs.update(nsig=nsig, nskip_risk=nskip_risk, ncancel=ncancel, nexp=nexp, nskip_tgt=nskip_tgt)
    return t


def month_t(t, col='Rn', first=None, last=None):
    """t-stat of monthly summed R (months with no trades count as 0)."""
    if len(t) < 5: return np.nan
    m = t.groupby(t.et.dt.to_period('M'))[col].sum()
    idx = pd.period_range(first or m.index.min(), last or m.index.max(), freq='M')
    m = m.reindex(idx, fill_value=0.0)
    return m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))


def summ(t, split='2024-01-01'):
    if len(t) == 0:
        return dict(n=0, win=np.nan, Rg=np.nan, Rn=np.nan, h1=0, h2=0, t=np.nan)
    a = t[t.et < split]; b = t[t.et >= split]
    return dict(n=len(t), win=(t.etype == 1).mean() * 100, Rg=t.Rg.mean(), Rn=t.Rn.mean(),
                h1=a.Rn.sum(), h2=b.Rn.sum(), h1g=a.Rg.sum(), h2g=b.Rg.sum(),
                t=month_t(t), tg=month_t(t, 'Rg'), tmo=(t.etype == 2).mean() * 100,
                posRn=(t.Rn > 0).mean() * 100)


def line(name, s):
    if s['n'] == 0: return f"{name:<46} n=0"
    return (f"{name:<46} n={s['n']:5d} win={s['win']:5.1f}% Rg={s['Rg']:+.3f} Rn={s['Rn']:+.3f} "
            f"halves net {s['h1']:+7.1f}/{s['h2']:+7.1f}R t={s['t']:+.2f} (gross t={s['tg']:+.2f}) timeouts={s['tmo']:.0f}%")
