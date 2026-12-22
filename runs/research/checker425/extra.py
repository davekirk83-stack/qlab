import pandas as pd, numpy as np, warnings; warnings.simplefilter('ignore')
from run import *
pd.set_option('display.width',250); pd.set_option('display.max_columns',40); pd.set_option('display.float_format',lambda x:f'{x:.1f}')
D={s:load(s) for s in IDX}
def book(sel,one=True,syms=IDX):
    out=[]
    for s in syms:
        d=D[s][0]; w=weekly(d); r=rsi(d.close); t=trades(d,r,[p+1 for p in w.lastpos[sel(w)].values],one); t['sym']=s; out.append(t)
    return pd.concat(out,ignore_index=True)
T1=book(lambda w:w.loss)
rows=[summ(T1[T1.sym.isin(US2)&(T1.entry.dt.year>2000)],'WSL1 one-pos SPX+NDX ex-2000'),summ(T1[T1.entry.dt.year>2000],'WSL1 one-pos all16 ex-2000'),
 summ(T1[T1.sym.isin(['SPX','NDX','DJI','RUT'])],'WSL1 one-pos US4'),summ(T1[~T1.sym.isin(US2)],'WSL1 one-pos other 14')]
for s in ('SPX','NDX','DJI','RUT'):
    for nm,sel in (('LOSS',lambda w:w.loss),('wk<-2%',lambda w:w.ret<-0.02),('wk<-2% notLOSS',lambda w:(w.ret<-0.02)&~w.loss)):
        rows.append(summ(book(sel,True,[s]),f'{s} {nm} one-pos'))
print(pd.DataFrame(rows).to_string(index=False))
# weekly-return-matched comparison: mean weekly ret of LOSS weeks
for syms,nm in ((US2,'SPX+NDX'),(IDX,'all16')):
    a=[];
    for s in syms:
        w=weekly(D[s][0]); a.append(w[w.loss&(w.lastpos>=199)].ret)
    a=pd.concat(a); print(nm,'LOSS weeks: mean weekly ret %.2f%%, share <-2%%: %.0f%%, share up weeks %.0f%%'%(100*a.mean(),100*(a<-0.02).mean(),100*(a>0).mean()))
