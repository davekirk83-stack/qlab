import pandas as pd, numpy as np
C=pd.read_pickle('C.pkl');M=pd.read_pickle('M.pkl')
lr=np.log(C).diff(); mk=lr.where(M.shift(1,fill_value=False)).mean(axis=1).values
T=pd.read_csv('A_trades.csv',parse_dates=['d']); T=T[T.d>='2016-01-01']
idx=C.index; s=pd.Series(np.arange(len(idx)),index=idx)
a=s[T.d].values
auth=np.array([np.exp(np.nansum(mk[i+1:i+7]))-1 for i in a])
print('mine bm',T.bm.mean()*1e4,'author-style bm',auth.mean()*1e4,'diff bp',(T.bm.mean()-auth.mean())*1e4)
