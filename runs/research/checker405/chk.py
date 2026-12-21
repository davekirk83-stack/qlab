import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
R="/home/claude/qlab/"
def daily(name):
    d=pd.read_csv(R+f"data_daily/{name}.csv",index_col=0); d.index=pd.to_datetime(d.index,utc=True).tz_localize(None).normalize()
    s=d["close"].astype(float).dropna(); return s[~s.index.duplicated()]
def spx():
    h=pd.read_csv(R+"data_hist/SPX_yahoo.csv",index_col=0,parse_dates=True)["Close"].astype(float).dropna()
    d=daily("SPX"); s=pd.concat([h,d[d.index>h.index[-1]]]); return s[~s.index.duplicated()].sort_index()
def flags(c, drop_partial=True):
    # month-end series from actual last trading day of each month
    g=c.groupby(c.index.to_period("M"))
    m=g.last(); lastday=g.apply(lambda x:x.index[-1])
    if drop_partial:
        # last month is complete only if its last obs is within 4 calendar days of month end
        me=m.index[-1].to_timestamp("M")
        if (me-lastday.iloc[-1]).days>4: m=m.iloc[:-1]; lastday=lastday.iloc[:-1]
    at=lambda x: x.reindex(lastday.values).set_axis(m.index)
    F=pd.DataFrame(index=m.index)
    F["F1"]=m<m.rolling(10).mean()
    F["F2"]=m<m.shift(12)
    F["F3"]=at(c.rolling(50).mean()<c.rolling(200).mean())
    F["F4"]=m<0.9*at(c.rolling(252).max())
    F["F5"]=m<m.shift(6)
    v=np.log(c).diff().rolling(21).std(); q=v.rolling(2520,min_periods=1260).quantile(0.8)
    F["F6"]=at(v>q)
    valid=pd.DataFrame(index=m.index)
    valid["F1"]=m.rolling(10).mean().notna(); valid["F2"]=m.shift(12).notna(); valid["F3"]=at(c.rolling(200).mean().notna()); valid["F4"]=at(c.rolling(252).max().notna()); valid["F5"]=m.shift(6).notna(); valid["F6"]=at(q.notna())
    return m,F.fillna(False).astype(bool),valid.fillna(False).astype(bool),lastday
def follow(m,bear,cost=0.001,cash=None):
    """bear: bool series at month-ends. position for month t+1 = not bear[t]. returns monthly strategy returns indexed by month earned."""
    r=m.pct_change()
    pos=(~bear).astype(float).shift(1)           # held during month t decided at t-1
    sw=pos.diff().abs().fillna(0)
    out=pos*r - sw*cost
    if cash is not None: out=out+(1-pos)*cash.reindex(m.index).fillna(0)
    return out,pos,sw
def stats(ret,pos=None,sw=None):
    ret=ret.dropna(); n=len(ret)/12; eq=(1+ret).cumprod(); g=eq.iloc[-1]**(1/n)-1
    eq0=pd.concat([pd.Series([1.0]),eq]); dd=(eq0/eq0.cummax()-1).min()
    d=dict(g=g*100,dd=dd*100,score=g/abs(dd) if dd<0 else np.nan)
    if pos is not None:
        p=pos.reindex(ret.index); d["inv"]=p.mean()*100; d["sw"]=sw.reindex(ret.index).sum()/n*10
    return d
def fmt(d): return " ".join(f"{k}={v:+.2f}" if k in("g","dd") else f"{k}={v:.2f}" for k,v in d.items())
def win(s,a,b): return s[(s.index>=pd.Period(a,"M"))&(s.index<=pd.Period(b,"M"))]
