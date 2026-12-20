import pandas as pd,numpy as np
exec(open('chk.py').read().split("for mode in")[0])
D2='/home/claude/qlab/data_binance/';H=3600000
for var in ['strict','le','both_strict']:
  R=[]
  for s in ['BTCUSDT','ETHUSDT']:
    b=pd.read_csv(D2+s+'_5m.csv.gz');f=pd.read_csv(D2+s+'_fund.csv.gz')
    c=b.set_index(b.t.astype('int64')).c; f['t']=(f.t.astype('int64')+4*H)//(8*H)*(8*H); fv=f.f.values;ts=f.t.values
    for i in range(1,len(ts)):
      j=i-1;prev=fv[max(0,j-270):j]
      if len(prev)<90: continue
      x=fv[j];lt=(prev<x).mean();le=(prev<=x).mean()
      if var=='strict': hi=lt>=.9;lo=lt<=.1
      elif var=='le': hi=le>=.9;lo=le<=.1
      else: hi=lt>=.9;lo=le<=.1
      if hi==lo: continue
      d=-1 if hi else 1;T=ts[i]
      try:R.append((pd.Timestamp(T,unit='ms').year,d*(c[T-300000]/c[T-1800000-300000]-1)*1e4))
      except KeyError:pass
  r=pd.DataFrame(R,columns=['y','bp']);r=r[r.y>=2024];print(var,len(r),r.bp.mean().round(2))
