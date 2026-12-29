"""Doc 503 - US spot Bitcoin ETF daily net flows as a lead for Bitcoin (registered before the run).

ORIGIN: spot-BTC ETF creations/redemptions force authorised participants to buy/sell real bitcoin; investors
herd (flows autocorrelate). The flow is only public after the US close, so any follow-through must be
tradeable the NEXT day. Data: data_etf/etf_flows_tftc.json (714 days 2024-01-11..2026-10-22, BTC mark ~21:00 UTC).
RULES (fixed now, no tuning):
 z_T = (flow_T - mean(flow_{T-60..T-1})) / std(flow_{T-60..T-1}), need >=30 prior days.
 Entry = btcClose of day T+1 (conservative: signal is not public at the T mark). Exit = btcClose of T+1+hold.
 One position at a time (skip signals while one is open).
 F1 follow: z>=+1 long, z<=-1 short, hold 1 day.
 F3 follow: same, hold 3 days.
 C  capitulation: z<=-2 long, hold 3 days.
 Costs: 20bp round trip + 3bp per night held.
 Halves: H1 2024-01-11..2025-06-30, H2 2025-07-01..2026-10-22.
 PASS (money question): net mean >0 in BOTH halves, n>=40. Evidence question reported separately (t, vs all-days drift).
"""
import json, numpy as np, pandas as pd
import os,sys
SRC=os.environ.get('ETF_SRC','data_etf/etf_flows_tftc.json')
d = json.load(open(SRC))['days']
df = pd.DataFrame(d)[['date','netFlowUsd','btcCloseUsd']].dropna()
df['date'] = pd.to_datetime(df['date']); df = df.set_index('date')
f = df.netFlowUsd/1e6; px = df.btcCloseUsd.astype(float)
# days must be consecutive trading rows; mark gaps (weekends) are normal, price is on trading days only
mu = f.shift(1).rolling(60, min_periods=30).mean(); sd = f.shift(1).rolling(60, min_periods=30).std()
z = (f-mu)/sd
RT, NIGHT = 20.0, 3.0
def run(name, cond_long, cond_short, hold):
    rows=[]; i=0; idx=list(df.index); n=len(idx); busy=-1
    for k in range(n):
        if k<=busy or np.isnan(z.iloc[k]): continue
        side = 1 if cond_long(z.iloc[k]) else (-1 if cond_short(z.iloc[k]) else 0)
        if side==0: continue
        e=k+1; x=e+hold
        if x>=n: continue
        # calendar nights held
        nights=(idx[x]-idx[e]).days
        g=side*(px.iloc[x]/px.iloc[e]-1)*1e4
        rows.append(dict(sig=idx[k],side=side,gross=g,net=g-RT-NIGHT*nights,nights=nights)); busy=x
    t=pd.DataFrame(rows)
    return t
def rep(name,t):
    if t.empty: print(name,'no trades'); return
    h1=t[t.sig<='2025-06-30']; h2=t[(t.sig>'2025-06-30')&(t.sig<='2026-10-22')]; h3=t[t.sig>'2026-10-22']
    def s(x): return f"n {len(x):3d} gross {x.gross.mean():+7.1f} net {x.net.mean():+7.1f}bp win {100*(x.net>0).mean():3.0f}%" if len(x) else 'n 0'
    tt=t.net.mean()/(t.net.std()/np.sqrt(len(t))) if len(t)>2 else float('nan')
    print(f"{name}: ALL {s(t)} t {tt:.2f} | H1 {s(h1)} | H2 {s(h2)} | H3(unseen, after 22 Oct 2026) {s(h3)}")
    for sd_,lab in ((1,'long legs'),(-1,'short legs')):
        x=t[t.side==sd_]
        if len(x): print(f"    {lab}: {s(x)}")
    return t
if __name__=='__main__':
    print('days',len(df),df.index[0].date(),df.index[-1].date(),'z days',z.notna().sum())
    # benchmark: every day, long, same holds (drift tilt)
    for h in (1,3):
        r=[(px.iloc[k+1+h]/px.iloc[k+1]-1)*1e4 for k in range(len(px)-h-1)]
        r=np.array(r); print(f'BENCH all-days long hold {h}: mean gross {r.mean():+.1f}bp  (net of 20+3/night ~ {r.mean()-RT-NIGHT*h:+.1f})')
    out={}
    out['F1']=run('F1',lambda v:v>=1,lambda v:v<=-1,1); rep('F1 follow hold1',out['F1'])
    out['F3']=run('F3',lambda v:v>=1,lambda v:v<=-1,3); rep('F3 follow hold3',out['F3'])
    out['C']=run('C',lambda v:v<=-2,lambda v:False,3); rep('C capitulation long hold3',out['C'])
    for k,v in out.items(): v.to_csv(f'runs/research/etf513/{k}'+os.environ.get('ETF_TAG','')+'.csv',index=False)
    # descriptive: same-day (T-1 mark -> T mark) return vs flow, and next-day return vs flow, correlation
    r_same=px.pct_change(); r_next=px.pct_change().shift(-1)
    print('corr flow vs same-day ret',round(f.corr(r_same),3),' vs next-day ret',round(f.corr(r_next),3),' vs day+2',round(f.corr(px.pct_change().shift(-2)),3))
