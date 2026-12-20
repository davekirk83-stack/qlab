from eng import *
import pickle
ALL=FOUND+UNSEEN
FX3=['GBPUSD','EURUSD','AUDUSD']; IDX=['USATECHIDXUSD','USA500IDXUSD','GBRIDXGBP','USA30IDXUSD','DEUIDXEUR']
SC={s:(SYMS[s]*100 if s in FX3 else SYMS[s]) for s in ALL}   # scale-corrected spreads
def line(tag,d):
    l=d[d.side=='L']; s=d[d.side=='S']
    f=lambda x,p: x[x.per==p].res.sum()
    return f"{tag:22s} n={len(d):5d} A {f(d,'A'):+7.1f} B {f(d,'B'):+7.1f} | L {f(l,'A'):+6.1f}/{f(l,'B'):+6.1f} S {f(s,'A'):+6.1f}/{f(s,'B'):+6.1f}"
def table(title,spreads=None,mult=1.0,groups=True,**kw):
    print('\n==',title,flush=True); R={}
    for s in ALL:
        sp=None if spreads is None else spreads[s]
        if sp is None: sp=SYMS[s]
        R[s]=both(s,spread=sp*mult,**kw); print(line(NAME[s],R[s]),flush=True)
    for nm,g in (('FOUND',FOUND),('UNSEEN',UNSEEN),('FX3',FX3),('IDX5',IDX)):
        print(line('  pooled '+nm,pd.concat([R[x] for x in g])))
    return R
base=table('BASE as specified (reproduction)')
basec=table('BASE, FX spreads scale-corrected (x100 for GBPUSD/EURUSD/AUDUSD: 1.8/1.5/1.5 pips)',SC)
table('ZERO cost',{s:0.0 for s in ALL})
table('1a rollover 5x spread 20:45-22:15, spec spreads',roll_mult=5)
table('1a rollover 5x spread, scale-corrected',SC,roll_mult=5)
table('1b no new rung fill 20:45-22:15, spec spreads',roll_block=True)
table('1b no new rung fill 20:45-22:15, scale-corrected',SC,roll_block=True)
ts=table('2 TRUE short (L unchanged), spec spreads',true_short=True)
tsc=table('2 TRUE short, scale-corrected',SC,true_short=True)
table('3 costs doubled, spec spreads',mult=2)
table('3 costs doubled, scale-corrected',SC,mult=2)
table('3 costs doubled, scale-corrected, true short',SC,mult=2,true_short=True)
print('\n== no hour restriction, found-on, spreads 2.2/.7/1.5/.00012/.012')
sp0=dict(zip(FOUND,[2.2,0.7,1.5,0.00012,0.012])); R=[]
for s in FOUND:
    d=both(s,hours=None,spread=sp0[s]); R.append(d); print(line(NAME[s],d),flush=True)
print(line('  pooled',pd.concat(R)))
print('\n== 4/5 hour windows (start hours), pooled; spec spreads | scale-corrected; mirror shorts')
for nm,hs in (('20-23',(20,21,22)),('21-24',(21,22,23)),('22-01',(22,23,0)),('23-02',(23,0,1)),('00-03',(0,1,2)),('03-06',(3,4,5)),('07-10 placebo',(7,8,9)),('13-16 placebo',(13,14,15)),('16-19',(16,17,18))):
    for gn,g in (('FX3',FX3),('IDX5',IDX),('USDJPY',['USDJPY']),('Gold',['XAUUSD'])):
        d=pd.concat([both(s,hours=hs) for s in g])
        dc=pd.concat([both(s,hours=hs,spread=SC[s]) for s in g]) if gn=='FX3' else d
        dt=pd.concat([both(s,hours=hs,spread=SC[s],true_short=True) for s in g])
        print(f"{nm:14s} {gn:6s} spec: "+line('',d)[22:]+" || corrected A %+.1f B %+.1f || corr+trueshort A %+.1f B %+.1f"%(AB(dc)[1],AB(dc)[2],AB(dt)[1],AB(dt)[2]),flush=True)
pickle.dump(dict(base=base,basec=basec,ts=ts,tsc=tsc),open(D+'stress.pkl','wb'))
