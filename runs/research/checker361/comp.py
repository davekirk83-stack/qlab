from data import *
import glob
NY='America/New_York'
mm=merged(); d=to5(mm); mine=pd.DatetimeIndex(d.ts)
def cmp(name,fts,lo,hi):
    fts=pd.DatetimeIndex(fts); my=mine[(mine>=lo)&(mine<=hi)]
    miss=my.difference(fts); extra=fts.difference(my)
    ny=miss.tz_localize('UTC').tz_convert(NY); hm=ny.hour*60+ny.minute
    rth=((hm>=570)&(hm<960)).sum()
    hrs=pd.Series(ny.hour).value_counts().sort_index()
    print('%s: mine %d file %d | in mine not file %d on %d UTC days (%d NY days), RTH %d | in file not mine %d'%(name,len(my),len(fts),len(miss),len(set(miss.date)),len(set(ny.date)),rth,len(extra)))
    print('   NY-hour dist of missing:',hrs.to_dict())
    return miss
allm=[]
for y in range(2020,2026):
    f=pd.concat([pd.read_csv(x,usecols=[0]) for x in sorted(glob.glob(R+'data_nq_cache/nq_5m_%d_*.csv.gz'%y))])
    fts=pd.to_datetime(f.iloc[:,0],utc=True).dt.tz_localize(None)
    lo=max(fts.min(),pd.Timestamp('%d-01-01'%y)); hi=pd.Timestamp('%d-12-31 23:59'%y)
    print('  file span',fts.min(),fts.max(),'dups',fts.duplicated().sum())
    allm.append(cmp(str(y),fts,pd.Timestamp('%d-01-01'%y),hi))
f=pd.read_csv(R+'data_nq_cache/nq_5m.csv',usecols=[0]); fts=pd.to_datetime(f.iloc[:,0],utc=True).dt.tz_localize(None)
print('nq_5m.csv span',fts.min(),fts.max(),'dups',fts.duplicated().sum())
ms=cmp('nq_5m.csv',fts,fts.min(),fts.max())
# are missing bars exactly the fill-file days?
fl=fill(); fd=set(fl.ts.dt.date)
A=pd.DatetimeIndex(np.concatenate([x.values for x in allm]))
print('missing bars 2020-25 on fill-file dates: %d of %d'%(sum(x in fd for x in A.date),len(A)))
print('nq_5m.csv missing on fill dates: %d of %d'%(sum(x in fd for x in ms.date),len(ms)))
print('missing days per year not in fill:',sorted(set(x for x in A.date if x not in fd))[:20])
print(sorted(set(ms.date)))
