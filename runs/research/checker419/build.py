"""Independent checker build for doc 419. Own code; reads only raw files. Output: my_panel.pkl in scratch + small text."""
import pandas as pd, numpy as np, glob, os, sys
ROOT = '/home/claude/qlab'
SCR = '/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad'
ANN = {'10-K', '10-KT', '20-F'}
ANN_ALL = ANN | {'10-K/A', '20-F/A'}

facts = pd.read_pickle(f'{SCR}/facts.pkl')
facts = facts[facts.unit.isin(['USD', 'shares'])].copy()
for c in ('start', 'end', 'filed'):
    facts[c] = pd.to_datetime(facts[c])
facts['dur'] = (facts.end - facts.start).dt.days

snap = pd.read_csv(f'{ROOT}/data_fund/yf/snapshot.csv').set_index('ticker')
mem = pd.read_csv(f'{ROOT}/data_stocks_sp500_membership.csv', parse_dates=['start_date', 'end_date'])
mem['ticker'] = mem.ticker.str.replace('.', '-', regex=False)
# ticker renames: join the old spell to the new ticker only where the old spell ends the day the new one starts
REN = {'FB':'META','BLL':'BALL','ABC':'COR','FLT':'CPAY','PEAK':'DOC','HCP':'PEAK','BK':'BNY','ANTM':'ELV','WLP':'ANTM','BHGE':'BKR','WLTW':'WTW',
       'COG':'CTRA','HRS':'LHX','UTX':'RTX','TMK':'GL','RE':'EG','FISV':'FI','CBG':'CBRE','PKI':'RVTY','FBHS':'FBIN','SYMC':'NLOK','NLOK':'GEN',
       'KORS':'CPRI','PCLN':'BKNG','DISCA':'WBD','VIAC':'PARA','CTL':'LUMN','ADS':'BFH','HFC':'DINO','JEC':'J','LB':'BBWI','CBS':'VIAC',
       'WFM':'WFM','DLPH':'APTV','TSO':'ANDV','KFT':'MDLZ','BBT':'TFC','FB_':'META','LLL':'LHX','ZMH':'ZBH','CCE':'CCEP','WYN':'WH','SNI':'SNI'}
changed = True; ren_applied = []
while changed:
    changed = False
    for old, new in REN.items():
        o = mem[mem.ticker == old]; n = mem[mem.ticker == new]
        if o.empty or n.empty or old == new: continue
        if o.end_date.max() == n.start_date.min():
            mem.loc[mem.ticker == old, 'ticker'] = new; ren_applied.append((old, new)); changed = True
print('renames joined', ren_applied)

def first_filed(df):
    """earliest-filed value per (tag,end) -> dict[(tag,end)] = (val, filed)"""
    df = df.sort_values('filed', kind='stable')
    g = df.drop_duplicates(['tag', 'end'], keep='first')
    return {(t, e): (v, f) for t, e, v, f in zip(g.tag, g.end, g.val, g.filed)}

def month_ends(a, b):
    return pd.date_range(a, b, freq='ME')

DATES = month_ends('2011-06-30', '2026-11-30')
rows = []
fyrows = []
for tk, d in facts.groupby('ticker'):
    pxf = f'{ROOT}/data_fund/px/{tk}.csv.gz'; stf = f'{ROOT}/data_stocks/{tk}.csv.gz'
    if not (os.path.exists(pxf) and os.path.exists(stf)):
        continue
    m = mem[mem.ticker == tk]
    if m.empty:
        continue
    px = pd.read_csv(pxf, parse_dates=['Date']).set_index('Date')
    st = pd.read_csv(stf, parse_dates=['Date']).set_index('Date')['Close']
    splits = px['Stock Splits'][px['Stock Splits'] > 0]
    ann = d[d.form.isin(ANN_ALL)]
    inst = first_filed(ann[ann.start.isna()])
    durf = first_filed(ann[(ann.dur >= 340) & (ann.dur <= 385)])
    # fiscal years: each original annual filing -> latest balance-sheet date in it
    orig = d[d.form.isin(ANN_ALL) & d.start.isna() & d.tag.isin(['Assets', 'StockholdersEquity', 'Liabilities'])]
    fy = orig.groupby('filed').end.max().reset_index().sort_values('filed').drop_duplicates('end', keep='first')
    fy = fy[(fy.filed - fy.end).dt.days.between(0, 200)]
    ends_all = sorted(set(e for (t, e) in inst if t == 'Assets'))
    recs = []
    en = d[d.tag == 'EntityCommonStockSharesOutstanding'].sort_values('end')
    ent = en.groupby('filed').val.last().to_dict()
    for avail, fe in zip(fy.filed, fy.end):
        def I(tag, e=fe):
            v = inst.get((tag, e))
            return v[0] if v is not None and v[1] <= avail else np.nan
        def D(tag, e=fe):
            v = durf.get((tag, e))
            return v[0] if v is not None and v[1] <= avail else np.nan
        def first(*vals):
            for v in vals:
                if not np.isnan(v):
                    return v
            return np.nan
        pe = [e for e in ends_all if 340 <= (fe - e).days <= 390]
        pe = pe[-1] if pe else pd.NaT
        r = dict(ticker=tk, avail=avail, fy_end=fe)
        r['ebit'] = D('OperatingIncomeLoss')
        r['pretax'] = first(D('IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest'),
                            D('IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'))
        r['intexp'] = first(D('InterestExpense'), D('InterestExpenseNonoperating'))
        r['ca'] = I('AssetsCurrent'); r['cl'] = I('LiabilitiesCurrent'); r['ppe'] = I('PropertyPlantAndEquipmentNet')
        cash = I('CashAndCashEquivalentsAtCarryingValue'); sti = I('ShortTermInvestments')
        r['cash'] = first(I('CashCashEquivalentsAndShortTermInvestments'), np.nansum([cash, sti]) if not np.isnan(cash) else np.nan)
        ltd_nc = first(I('LongTermDebtNoncurrent'), I('LongTermDebtAndCapitalLeaseObligations'))
        ltd_c = I('LongTermDebtCurrent'); stb = I('ShortTermBorrowings'); cp = I('CommercialPaper'); dc = I('DebtCurrent')
        cur = first(dc, np.nansum([ltd_c, stb, cp]) if not all(np.isnan([ltd_c, stb, cp])) else np.nan)
        if np.isnan(ltd_nc):
            lt_tot = I('LongTermDebt')          # total incl. current portion
            if not np.isnan(lt_tot):
                ltd_nc = lt_tot - (0 if np.isnan(ltd_c) else ltd_c)
        r['ltd'] = ltd_nc; r['curdebt'] = cur
        r['debt_any'] = not (np.isnan(ltd_nc) and np.isnan(cur))
        r['debt'] = np.nansum([ltd_nc, cur])
        r['mi'] = I('MinorityInterest')
        sh = durf.get(('WeightedAverageNumberOfDilutedSharesOutstanding', fe))
        if sh is None or sh[1] > avail:
            sh = durf.get(('WeightedAverageNumberOfSharesOutstandingBasic', fe))
        r['sh'] = sh[0] if sh is not None and sh[1] <= avail else np.nan
        r['sh_raw'] = r['sh']
        e_ = ent.get(avail, np.nan); c_ = I('CommonStockSharesOutstanding')
        ref = e_ if not np.isnan(e_) and e_ > 0 else c_
        r['sh_ref'] = ref; r['sh_fix'] = ''
        if not np.isnan(ref) and ref > 0:
            if np.isnan(r['sh']) or r['sh'] <= 0:
                r['sh'] = ref; r['sh_fix'] = 'ref_only'
            else:
                q_ = r['sh'] / ref
                if not 0.5 <= q_ <= 2.0:
                    for k in (1e3, 1e6, 1e-3):
                        if 0.5 <= q_ * k <= 2.0:
                            r['sh'] = r['sh'] * k; r['sh_fix'] = 'scale%g' % k; break
                    else:
                        r['sh_fix'] = 'mismatch'
        # F-score inputs
        for nm, fn, tag in [('ni', D, 'NetIncomeLoss'), ('cfo', D, 'NetCashProvidedByUsedInOperatingActivities'), ('ta', I, 'Assets'),
                            ('gp', D, 'GrossProfit'), ('shb', D, 'WeightedAverageNumberOfSharesOutstandingBasic')]:
            r[nm] = fn(tag); r[nm + '0'] = fn(tag, pe) if pe is not pd.NaT else np.nan
        def rev(e):
            return first(*[D(t, e) for t in ('Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet',
                                             'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueGoodsNet')])
        def cogs(e):
            return first(*[D(t, e) for t in ('CostOfGoodsAndServicesSold', 'CostOfRevenue', 'CostOfGoodsSold')])
        if np.isnan(r['ni']): r['ni'] = D('ProfitLoss')
        if np.isnan(r['ni0']) and pe is not pd.NaT: r['ni0'] = D('ProfitLoss', pe)
        r['ni_tag'] = not np.isnan(D('NetIncomeLoss'))
        r['rev'] = rev(fe); r['rev0'] = rev(pe) if pe is not pd.NaT else np.nan
        if np.isnan(r['gp']) : r['gp'] = r['rev'] - cogs(fe)
        if np.isnan(r['gp0']) and pe is not pd.NaT: r['gp0'] = r['rev0'] - cogs(pe)
        def ltd_at(e):
            a = first(I('LongTermDebtNoncurrent', e), I('LongTermDebtAndCapitalLeaseObligations', e), I('LongTermDebt', e))
            return a
        r['l1'] = ltd_at(fe); r['l0'] = ltd_at(pe) if pe is not pd.NaT else np.nan
        r['ca0'] = I('AssetsCurrent', pe) if pe is not pd.NaT else np.nan
        r['cl0'] = I('LiabilitiesCurrent', pe) if pe is not pd.NaT else np.nan
        recs.append(r)
    if not recs:
        continue
    F = pd.DataFrame(recs).sort_values('avail')
    # Piotroski: missing fails
    def gt(a, b):
        return ((a > b) & a.notna() & b.notna()).astype(int)
    roa = F.ni / F.ta; roa0 = F.ni0 / F.ta0
    F['f'] = (gt(F.ni, 0 * F.ni) + gt(F.cfo, 0 * F.cfo) + gt(roa, roa0) + gt(F.cfo, F.ni) + gt(F.l0 / F.ta0, F.l1 / F.ta)
              + gt(F.ca / F.cl, F.ca0 / F.cl0) + ((F.shb <= F.shb0 * 1.001) & F.shb.notna() & F.shb0.notna()).astype(int)
              + gt(F.gp / F.rev, F.gp0 / F.rev0) + gt(F.rev / F.ta, F.rev0 / F.ta0))
    F['have_prior'] = F.ta0.notna()
    fyrows.append(F)
    # TTM EBIT from 10-Qs: FY + YTD(cur) - YTD(prior year same period), both first-filed
    q = d[(d.tag == 'OperatingIncomeLoss') & d.start.notna()].sort_values('filed', kind='stable')
    qf = q.drop_duplicates(['start', 'end'], keep='first')
    qd = {(s, e): (v, f) for s, e, v, f in zip(qf.start, qf.end, qf.val, qf.filed)}
    q10 = q[q.form == '10-Q']
    ttm = []   # (filed, ttm value, fy_end base)
    fy_ends = list(F.fy_end)
    for fe in fy_ends:
        base = durf.get(('OperatingIncomeLoss', fe))
        if base is None:
            continue
        cand = q10[(q10.start > fe - pd.Timedelta(days=10)) & (q10.start < fe + pd.Timedelta(days=10)) & (q10.dur < 300)]
        for s, e, v, fl in zip(cand.start, cand.end, cand.val, cand.filed):
            pri = [(k, x) for k, x in qd.items() if abs((k[0] - (s - pd.Timedelta(days=365))).days) <= 10
                   and abs((k[1] - (e - pd.Timedelta(days=365))).days) <= 10 and x[1] <= fl]
            if pri:
                ttm.append((fl, base[0] + v - pri[0][1][0], e))
    T = pd.DataFrame(ttm, columns=['filed', 'ttm', 'qend']).sort_values(['filed', 'qend']).drop_duplicates('filed', keep='last') if ttm else None
    # monthly rows
    pc = px['Close']
    for dt in DATES:
        if not ((m.start_date <= dt) & (m.end_date.isna() | (m.end_date > dt))).any():
            continue
        Fa = F[F.avail <= dt]
        if Fa.empty:
            continue
        a = Fa.iloc[-1]
        if (dt - a.fy_end).days > 548:
            continue
        p0 = pc[:dt]
        s0 = st[:dt]
        if p0.empty or s0.empty or (dt - p0.index[-1]).days > 7:
            continue
        nxt = dt + pd.offsets.MonthEnd(1)
        s1 = st[:nxt]
        if s1.index[-1] <= s0.index[-1]:
            continue
        ret = s1.iloc[-1] / s0.iloc[-1] - 1
        sf = splits[splits.index > a.avail][:dt + pd.Timedelta(days=36500)].prod() if len(splits) else 1.0
        mc = a.sh * sf * p0.iloc[-1]
        r = a.to_dict(); r.update(date=dt, px=p0.iloc[-1], splitf=sf, mcap=mc, ret1=ret, pxdate=s0.index[-1], nxdate=s1.index[-1])
        hist = s0.iloc[-200:]
        r['a200'] = bool(len(hist) == 200 and s0.iloc[-1] > hist.mean())
        r['ttm'] = np.nan
        if T is not None:
            Ta = T[(T.filed <= dt) & (T.filed > a.avail) & (T.qend > a.fy_end)]
            if len(Ta):
                r['ttm'] = Ta.iloc[-1].ttm
        rows.append(r)

P = pd.DataFrame(rows)
P['sector'] = P.ticker.map(snap.sector)
P['ev'] = P.mcap + P.debt - P.cash.fillna(0) + P.mi.fillna(0)
P.to_pickle(f'{SCR}/my_panel.pkl')
pd.concat(fyrows).to_pickle(f'{SCR}/my_fy.pkl')
print(P.shape, P.ticker.nunique(), P.date.min(), P.date.max())
