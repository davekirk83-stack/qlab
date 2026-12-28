"""Independent simulator for 'DK v2 longs' (BTC), written from the rule text only (checker 488).
Does not import any src/research code. Variants are switches so the differences from the original can be measured."""
import numpy as np, pandas as pd, os
ROOT='/home/claude/qlab'; HERE=os.path.dirname(os.path.abspath(__file__))
SLIP=0.0014; NS15=15*60*10**9; DAY=86400*10**9
_c={}
def bars():
    if 'b' not in _c:
        pk=f'{HERE}/bars15.pkl'
        if os.path.exists(pk): b=pd.read_pickle(pk)
        else:
            df=pd.read_csv(f'{ROOT}/data_binance/BTCUSDT_5m.csv.gz')
            df.index=pd.to_datetime(df['t'].astype('int64'),unit='ms',utc=True)
            b=df.resample('15min',label='left',closed='left').agg({'o':'first','h':'max','l':'min','c':'last','v':'sum'}).dropna()
            b.to_pickle(pk)
        _c['b']=b
    return _c['b']
def cpi_times():
    return sorted(pd.Timestamp(x+' 08:30',tz='America/New_York').tz_convert('UTC') for x in open(f'{ROOT}/data_cpi_dates.txt').read().split())

def run(weights=(10,20,30,40),hours=(7,13),late=0,exec_delay=False,no_tp_on_fill_bar=False,through=0.0,
        deep_src='daily',block_unfilled=True,warm='full',ctx_peek=False,level_peek=False,cpi_mode='bar',start='2021-01-01',end='2026-12-01',stop_k=1.0):
    b=bars()
    if warm=='2021': b=b.loc['2021':]
    w=np.array(weights,float); w=w/w.sum()
    T=b.index; tns=T.as_unit('ns').asi8; O=b.o.values;H=b.h.values;L=b.l.values;C=b.c.values; N=len(C)
    d=b.resample('1D').agg({'h':'max','l':'min','c':'last'}).dropna()
    pc=d.c.shift(1); tr=np.maximum(d.h-d.l,np.maximum((d.h-pc).abs(),(d.l-pc).abs()))
    atrp=(tr.rolling(14).mean()/d.c).values; hh20=d.h.rolling(20).max().values
    up=((d.c>d.c.rolling(50).mean())&(d.c>d.c.rolling(200,min_periods=120 if warm=='2021' else 200).mean())).values
    dcl=d.c.values; dn=d.index.as_unit('ns').asi8
    cpib=set(int(x.value)-NS15 for x in cpi_times())           # bar that ENDS at the release
    cpia=np.array(sorted(cpib)); cpiw=set(int(x.value)+m*NS15 for x in cpi_times() for m in range(-2,8))   # live book: flat from 30 min before to 2h after
    hrs=T.hour.values; mins=T.minute.values
    i=max(np.searchsorted(tns,pd.Timestamp(start,tz='UTC').value),96*30 if warm=='2021' else 96); iend=min(np.searchsorted(tns,pd.Timestamp(end,tz='UTC').value),N-2)
    out=[]; free=0
    while i<iend:
        t0=tns[i]
        if not(mins[i]==0 and hrs[i] in hours and t0>free): i+=1; continue
        di=np.searchsorted(dn,t0-(t0%DAY))-(0 if ctx_peek else 1)     # index of the last COMPLETED day
        if di<20 or np.isnan(atrp[di]) or np.isnan(hh20[di]): i+=1; continue
        k0=i+(1 if level_peek else 0); level=L[k0-96:k0].min()*0.997; lastc=C[i-1]
        refc=dcl[di] if deep_src=='daily' else lastc
        if lastc>level*1.03 or not(refc<=0.85*hh20[di] or up[di]): i+=1; continue
        step=float(np.clip(0.3*atrp[di],0.006,0.03)); bids=level*(1-step*np.arange(4)); stop=bids[3]*(1-stop_k*step)
        nxc=cpia[np.searchsorted(cpia,t0)] if np.searchsorted(cpia,t0)<len(cpia) else 9e18
        done=np.zeros(4,bool); qty=cost=pnl=0.0; part=False; kf=-1; res=None; why=''; kend=min(N-2,i+96*7); p=i+late; k=p
        ex=(lambda k,px: O[k+1]) if exec_delay else (lambda k,px: px)
        while k<=kend:
            newfill=False
            if tns[k]<t0+2*DAY:
                for r in range(4):
                    if done[r]: continue
                    if late and k==p and O[k]<=bids[r]: px=O[k]*1.0009; hit=True       # already through when placed: bought at market
                    else: hit=L[k]<=bids[r]*(1-through); px=ex(k,bids[r])
                    if hit:
                        done[r]=True; newfill=True
                        if w[r]>0:
                            qty+=w[r]; cost+=w[r]*px
                            if kf<0: kf=k
            elif qty<=0: break
            if qty>0:
                avg=cost/qty
                if L[k]<=stop: res=pnl+qty*(ex(k,stop)*(1-SLIP)-avg); why='stop'; break
                if (tns[k]>=nxc if cpi_mode=='sticky' else (int(tns[k]) in cpiw if cpi_mode=='window' else int(tns[k]) in cpib)): res=pnl+qty*(C[k]*(1-SLIP)-avg); why='cpi'; break
                if k>kf and not(no_tp_on_fill_bar and newfill):
                    if not part and H[k]>=avg*1.015: q=qty/3; pnl+=q*(ex(k,avg*1.015)-avg); qty-=q; cost=avg*qty; part=True
                    if H[k]>=avg*1.03: res=pnl+qty*(ex(k,avg*1.03)-avg); why='tp'; break
            k+=1
        if kf<0:
            free=(t0+DAY) if block_unfilled else 0      # paper book: ladder stays out 48h; i jumps below
            i=(k if block_unfilled else i+1); continue
        if res is None: k=kend; avg=cost/qty; res=pnl+qty*(C[k]*(1-SLIP)-avg); why='time'
        filled=float((w*done).sum())
        out.append(dict(set=T[i],hour=int(hrs[i]),fh=int(hrs[kf]),end=T[k],n=int(done.sum()),ret=100*res/level,fill=filled,why=why,step=step,part=part))
        free=max(tns[k],t0+DAY); i=k+1
    return pd.DataFrame(out).set_index('set')

def dd(x):
    c=np.concatenate([[0],np.cumsum(np.asarray(x,float))]); return float((c-np.maximum.accumulate(c)).min())
def summ(t):
    h=len(t)//2; r=t.ret.values
    return dict(n=len(t),mean=r.mean(),h1=r[:h].mean(),h2=r[h:].mean(),tot=r.sum(),dd=dd(r))
WS={'10/20/30/40':(10,20,30,40),'20/30/30/20':(20,30,30,20),'25x4':(25,25,25,25),'40/30/20/10':(40,30,20,10),'50/50/0/0':(50,50,0,0)}
PAPER=dict(deep_src='daily',block_unfilled=True,warm='full')      # as the rule text / live paper book (src/revx_dkv2.py)
SCRIPT=dict(deep_src='15m',block_unfilled=False,warm='2021',cpi_mode='sticky')      # as dk_v2_review.py actually computes
def line(k,t):
    s=summ(t); f=t[t.n==4]
    return f"{k:12s} n={s['n']:3d} mean={s['mean']:+.3f} halves={s['h1']:+.3f}/{s['h2']:+.3f} total={s['tot']:+6.1f} worstfall={s['dd']:+5.1f} | 4-rung n={len(f)} mean={f.ret.mean():+.2f} sum={f.ret.sum():+.1f}; 1-3 rung sum={t.ret[t.n<4].sum():+.1f}"
if __name__=='__main__':
    for nm,o in (('PAPER-BOOK RULES (rule text; daily close for the flush test; unfilled ladder blocks 48h)',PAPER),('SCRIPT-ALIGNED (15-min close for flush test; unfilled ladder does not block; data from 2021 only)',SCRIPT)):
        print(nm)
        for k,v in WS.items(): print('  '+line(k,run(v,**o)))
