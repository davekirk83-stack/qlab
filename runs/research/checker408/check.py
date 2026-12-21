"""Independent rebuild of the doc-408 value scan. Does not use src/value_scan.py."""
import pandas as pd, numpy as np, os, sys
R='/home/claude/qlab'
snap=pd.read_csv(f'{R}/data_fund/yf/snapshot.csv').set_index('ticker')
st=pd.read_csv(f'{R}/data_fund/yf/statements.csv.gz')
st['end']=pd.to_datetime(st['end'])
fx=pd.read_csv(f'{R}/data_fxmacro/BIS_WS_XRU.csv.gz')
fx=fx[(fx.FREQ=='D')&(fx.COLLECTION=='A')]
def lastfx(cur,area):
    x=fx[(fx.CURRENCY==cur)&(fx.REF_AREA==area)].dropna(subset=['OBS_VALUE']).sort_values('TIME_PERIOD')
    return float(x.OBS_VALUE.iloc[-1]), x.TIME_PERIOD.iloc[-1]
GBP,gd=lastfx('GBP','GB'); EUR,ed=lastfx('EUR','XM')
PERUSD={'USD':1.0,'GBP':GBP,'EUR':EUR}
print('fx per USD',PERUSD,gd,ed,file=sys.stderr)
EXCL={'Financial Services','Utilities','Real Estate'}
piv={k:g.pivot_table(index='end',columns='item',values='val',aggfunc='first').sort_index() for k,g in st.groupby(['ticker','stmt'])}
def g(row,*names):
    for n in names:
        if row is not None and n in row.index and pd.notna(row[n]): return float(row[n])
    return np.nan
rows=[]
for t in snap.index:
    s=snap.loc[t]; mkt='UK' if t.endswith('.L') else 'US'
    IS=piv.get((t,'is')); BS=piv.get((t,'bs')); CF=piv.get((t,'cf'))
    r=dict(ticker=t,mkt=mkt,sector=s.sector,name=s.shortName)
    # choose latest complete year: needs total assets, net income, op cash flow
    ends=[]
    if IS is not None and BS is not None and CF is not None:
        for e in sorted(set(IS.index)&set(BS.index)&set(CF.index),reverse=True):
            if pd.notna(g(BS.loc[e],'Total Assets')) and pd.notna(g(IS.loc[e],'Net Income')) and pd.notna(g(CF.loc[e],'Operating Cash Flow')):
                ends.append(e)
    allends=sorted(set(IS.index) if IS is not None else [],reverse=True)
    r['newest_end']=allends[0] if allends else pd.NaT
    r['n_complete']=len(ends)
    if not ends: rows.append(r); continue
    e0=ends[0]; e1=ends[1] if len(ends)>1 else None
    r['end']=e0; r['skipped_newest']= (allends[0]!=e0)
    i0,b0,c0=IS.loc[e0],BS.loc[e0],CF.loc[e0]
    lcur='GBP' if s.currency=='GBp' else s.currency
    fcur=s.financialCurrency if isinstance(s.financialCurrency,str) else lcur
    r['lcur']=lcur; r['fcur']=fcur
    mc=s.marketCap  # listing currency major units
    conv=PERUSD.get(fcur,np.nan)/PERUSD.get(lcur,np.nan)  # fcur per lcur
    mc_f=mc*conv; r['mcap_fcur']=mc_f; r['mcap_usd_bn']=mc/PERUSD.get(lcur,np.nan)/1e9
    ebit=g(i0,'Operating Income'); r['ebit']=ebit; r['rev']=g(i0,'Total Revenue','Operating Revenue')
    debt=s.totalDebt if pd.notna(s.totalDebt) else g(b0,'Total Debt')
    cash=s.totalCash if pd.notna(s.totalCash) else g(b0,'Cash Cash Equivalents And Short Term Investments','Cash And Cash Equivalents')
    ev=mc_f+debt-cash; r['ev']=ev
    r['ev_bs']=mc_f+g(b0,'Total Debt')-g(b0,'Cash Cash Equivalents And Short Term Investments','Cash And Cash Equivalents')
    r['ev_yahoo']=s.enterpriseValue
    r['ev_ebit']=ev/ebit if ebit and ebit>0 and ev>0 else np.nan
    r['ey']=ebit/ev if ev and ev>0 else np.nan
    ca=g(b0,'Current Assets'); cl=g(b0,'Current Liabilities'); ppe=g(b0,'Net PPE')
    r['nwc']=ca-cl; r['ppe']=ppe
    cap_simple=(ca-cl)+ppe
    csti=g(b0,'Cash Cash Equivalents And Short Term Investments','Cash And Cash Equivalents'); cd=g(b0,'Current Debt And Capital Lease Obligation','Current Debt')
    if np.isnan(cd): cd=0
    nwc_g=(ca-csti)-(cl-cd)   # Greenblatt: ex cash, ex interest-bearing current debt
    cap_g=max(nwc_g,0)+ppe
    r['cap_simple']=cap_simple; r['cap_g']=cap_g
    r['roc_simple']=ebit/cap_simple if cap_simple>0 else np.nan
    r['roc_g']=ebit/cap_g if cap_g>0 else np.nan
    # Piotroski
    f={}; 
    ni=g(i0,'Net Income'); cfo=g(c0,'Operating Cash Flow'); ta=g(b0,'Total Assets')
    f['ni']=ni>0; f['cfo']=cfo>0; f['accr']=cfo>ni
    if e1 is not None:
        i1,b1,c1=IS.loc[e1],BS.loc[e1],CF.loc[e1]
        ta1=g(b1,'Total Assets')
        f['droa']=ni/ta > g(i1,'Net Income')/ta1
        l0=g(b0,'Long Term Debt'); l1=g(b1,'Long Term Debt')
        l0=0 if np.isnan(l0) else l0; l1=0 if np.isnan(l1) else l1
        f['dlev']=l0/ta < l1/ta1 or (l0==0 and l1==0)
        cr0=ca/cl; cr1=g(b1,'Current Assets')/g(b1,'Current Liabilities')
        f['dliq']=(cr0>cr1) if pd.notna(cr0) and pd.notna(cr1) else None
        sh0=g(b0,'Ordinary Shares Number','Share Issued'); sh1=g(b1,'Ordinary Shares Number','Share Issued')
        f['eq']=(sh0<=sh1) if pd.notna(sh0) and pd.notna(sh1) else None
        gm0=g(i0,'Gross Profit')/r['rev']; gm1=g(i1,'Gross Profit')/g(i1,'Total Revenue','Operating Revenue')
        f['dgm']=(gm0>gm1) if pd.notna(gm0) and pd.notna(gm1) else None
        at0=r['rev']/ta; at1=g(i1,'Total Revenue','Operating Revenue')/ta1
        f['dturn']=(at0>at1) if pd.notna(at0) and pd.notna(at1) else None
    r['fscore']=sum(1 for v in f.values() if v is True or v is np.True_)
    r['f_known']=sum(1 for v in f.values() if v is not None)
    for k,v in f.items(): r['f_'+k]=v
    # payout
    div=g(c0,'Cash Dividends Paid','Common Stock Dividend Paid'); rep=g(c0,'Repurchase Of Capital Stock','Common Stock Payments'); iss=g(c0,'Issuance Of Capital Stock','Common Stock Issuance')
    r['div']=div; r['rep']=rep; r['iss']=iss
    z=lambda x: 0 if np.isnan(x) else x
    r['npy']=(abs(z(div))+abs(z(rep))-abs(z(iss)))/mc_f
    # prices
    p=f'{R}/data_stocks/{t}.csv.gz'
    if os.path.exists(p):
        px=pd.read_csv(p,parse_dates=['Date']).set_index('Date').Close.dropna()
        r['px']=px.iloc[-1]; r['px_to']=px.index[-1]; r['npx']=len(px)
        r['above200']=bool(px.iloc[-1]>px.iloc[-200:].mean()) if len(px)>=200 else None
        ret=px.pct_change().dropna()
        w=ret[ret.index>px.index[-1]-pd.DateOffset(years=3)]
        if len(w)<400: w=ret.iloc[-252:]
        r['vol']=w.std()*np.sqrt(252)
        r['mom']=px.iloc[-22]/px.iloc[-253]-1 if len(px)>=253 else np.nan
    rows.append(r)
d=pd.DataFrame(rows).set_index('ticker')
elig=~d.sector.isin(EXCL)&d.sector.notna()&(d.ebit>0)&(d.ev>0)
for roc in ['roc_simple','roc_g']:
    for m in ['US','UK']:
        k=elig&(d.mkt==m)&d[roc].notna()
        a=d.loc[k,'ey'].rank(ascending=False); b=d.loc[k,roc].rank(ascending=False)
        tot=(a+b).rank(method='first')
        d.loc[k,'mf_'+roc]=tot; d.loc[k,'mfpct_'+roc]=tot/k.sum()
for m in ['US','UK']:
    k=elig&(d.mkt==m)
    d.loc[k,'am_rank']=d.loc[k,'ev_ebit'].rank()
    k=(d.mkt==m)&d.vol.notna()
    low=k&(d.vol<=d.loc[k,'vol'].median())&d.mom.notna()&d.npy.notna()
    d.loc[low,'cons_rank']=(d.loc[low,'mom'].rank(ascending=False)+d.loc[low,'npy'].rank(ascending=False)).rank(method='first')
for roc in ['roc_simple','roc_g']:
    d['comb_'+roc]=(d['mfpct_'+roc]<=0.30)&(d.fscore>=6)&(d.above200==True)
d.to_csv(f'{R}/runs/research/checker408/mine.csv')
print(d.shape, elig.sum(), d.comb_roc_simple.sum(), d.comb_roc_g.sum())
