from lib import *
def nw_t(x, L):
    x = x.dropna().values; n = len(x); m = x.mean(); e = x - m
    v = (e*e).sum()/n
    for k in range(1, min(L, n-1)+1): v += 2*(1-k/(L+1))*(e[k:]*e[:-k]).sum()/n
    return m/np.sqrt(max(v, 1e-12)/n)
def naive_t(x):
    x = x.dropna(); return x.mean()/x.std()*np.sqrt(len(x))
def series(sig, F, valid=None, start=None, end=None):
    """per-date series: tim_d = mean fwd of signal markets minus all-obs mean (dates with a signal); edge_d = signal markets minus the others."""
    ok = F.notna() if valid is None else (F.notna() & valid)
    if start: ok = ok & (F.index >= start)[:, None]
    if end: ok = ok & (F.index <= end)[:, None]
    Fv = F.where(ok); s = sig & ok
    allm = np.nanmean(Fv.values)
    a = Fv.where(s).mean(axis=1)
    return (a - allm).dropna(), (a - Fv.where((~s) & ok).mean(axis=1)).dropna(), int(s.values.sum()), np.nanmean(Fv.where(s).values), allm
def line(sig, F, L=10, **kw):
    td, ed, n, after, allm = series(sig, F, **kw)
    if n < 30 or len(ed) < 30: return f"n={n} (too few)"
    mon = lambda x: pd.Series(x.index.to_period("M"), index=x.index)
    yr = lambda x: x.groupby(x.index.year).mean()
    ty, ey = yr(td), yr(ed)
    return (f"n={n:6d} after={after:6.3f} all={allm:6.3f} | TIMING pooled={after-allm:6.3f} perdate={td.mean():6.3f} t_naive={naive_t(td):5.2f} t_NW={nw_t(td,L):5.2f} t_month={cl_t(td,mon(td))[1]:5.2f} yrs+={int((ty>0).sum())}/{len(ty)}"
            f" | EDGE={ed.mean():6.3f} t_naive={naive_t(ed):5.2f} t_NW={nw_t(ed,L):5.2f} t_month={cl_t(ed,mon(ed))[1]:5.2f} yrs+={int((ey>0).sum())}/{len(ey)}")
