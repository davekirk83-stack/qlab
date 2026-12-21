"""Doc 400 part 2 - platinum/palladium substitution spread. REGISTERED BEFORE RUN.
Mechanism: autocatalyst makers (the main buyers of both) can switch palladium<->platinum in gasoline/diesel catalysts when one is much cheaper
(CME, 'Substitution among platinum group metals'); that demand shift is a forced economic action that pulls the relative price back (with a lag of months).
RULE: R=log(P_pt/P_pd). z=(R - mean of previous 500 trading days)/std of previous 500 (shifted one day, no look-ahead).
Signal at close day t when |z|>2 (flat before): z>2 -> short Pt/long Pd; z<-2 -> long Pt/short Pd; enter at close t+1; exit at close when z crosses 0 or after 60 trading days.
Return = dollar-neutral: pair return = r_long - r_short, per day. COST 0.30% per leg per round trip (0.60% per trade). No financing for the neutral pair beyond that.
DATA: A) clean ETFs PPLT/PALL (2010-): the verdict. B) front futures PL=F/PA=F 1998-2009 (roll-contaminated, only a plausibility check; entries blocked on days with |pair return|>15%).
PASS (answer 1): net mean per trade >0, n>=15, total positive in ETF data, and positive in both halves by entry date. Statistics reported separately."""
import pandas as pd, numpy as np
def run(a,b,lab,start=None):
    d=pd.concat([a,b],axis=1,keys=['pt','pd']).dropna()
    r=np.log(d.pt/d['pd']);z=(r-r.rolling(500).mean().shift(1))/r.rolling(500).std().shift(1)
    ret=d.pct_change();pair=(ret.pt-ret['pd'])  # long Pt short Pd
    if start: z=z[z.index>=start]
    tr=[];pos=0;i=0;idx=z.index;n=len(idx)
    while i<n-2:
        zz=z.iloc[i]
        if pos==0 and abs(zz)>2 and not np.isnan(zz):
            pos=-1 if zz>0 else 1;ent=i+1;k=ent+1;acc=0
            # hold from close ent: pnl days ent+1..
            j=ent;pnl=0;
            while True:
                j+=1
                if j>=n:break
                p=pair.loc[idx[j]];pnl+=pos*p if abs(p)<0.15 else 0
                if np.sign(z.iloc[j])!=np.sign(zz) or j-ent>=60:break
            tr.append((idx[ent],idx[min(j,n-1)],pos,pnl-0.006));i=j;pos=0
        i+=1
    t=pd.DataFrame(tr,columns=['entry','exit','pos','net'])
    if len(t)==0: print(lab,'no trades');return t
    m=t.net.mean();h=t.entry.median()
    print(f'{lab}: n={len(t)} net/trade {m*100:+.2f}% total {t.net.sum()*100:+.1f}% win {np.mean(t.net>0)*100:.0f}% halves {t[t.entry<=h].net.mean()*100:+.2f}/{t[t.entry>h].net.mean()*100:+.2f} t {m/(t.net.std(ddof=1)/np.sqrt(len(t))):.2f}')
    return t
L=lambda n:pd.read_csv(f'data_commod/{n}.csv',index_col=0,parse_dates=True)['Close'].dropna()
tE=run(L('ETF_PPLT'),L('ETF_PALL'),'ETF 2010-')
tF=run(L('PLATINUM'),L('PALLADIUM'),'FUT 1998-2009 (z history from 1998)',None)
tF=tF[tF.entry<'2010-01-01'] if len(tF) else tF
if len(tF): print('futures entries before 2010: n',len(tF),'net/trade',round(tF.net.mean()*100,2),'total',round(tF.net.sum()*100,1))
tG=run(L('PLATINUM'),L('PALLADIUM'),'FUT all years (check vs ETF)')
tE.to_csv('runs/research/checker400/reg_ptpd_etf_trades.csv',index=False)
print(tE.to_string())
