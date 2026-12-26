exec(open('chk.py').read().split("pd.set_option")[0])
m=load('markets_confirm.csv').sample(3000,random_state=1)
hrs=[];last=[];gap=[];lastp=[];dl=[];n0=0
for r in m.itertuples():
    h=hist(r.cid)
    if h is None:continue
    hrs+=list(((h[:,0]%86400)/3600)[:3]);
    lastp.append((h[-1,1],r.yes))
    if pd.notna(r.clt): gap.append((h[-1,0]-r.clt.timestamp())/86400)
    if pd.notna(r.endt): dl.append((h[-1,0]-r.endt.timestamp())/86400)
print('bucket hour-of-day UTC counts',pd.Series(np.round(hrs,1)).value_counts().head(5).to_dict())
lp=pd.DataFrame(lastp,columns=['p','y']);print('last bucket p in {0,1} exact share',((lp.p<=.001)|(lp.p>=.999)).mean(),'| last bucket p side agrees with outcome',((lp.p>.5)==(lp.y==1)).mean())
print('last bucket ts minus closedTime days quantiles',np.round(pd.Series(gap).quantile([.05,.25,.5,.75,.95]).values,2))
print('last bucket ts minus endDate days',np.round(pd.Series(dl).quantile([.05,.25,.5,.75,.95]).values,2))
# lead-lag: for markets with closed after end, price at H=7 bucket vs bucket 1 earlier/later correlation to outcome
m2=load('markets_confirm.csv')
# check closedTime vs endDate
print('closed-end days quantiles',np.round(((m2.clt-m2.endt).dt.total_seconds()/86400).quantile([.05,.25,.5,.75,.95]).values,2))
# how often does entry (H=7) bucket come within 1 day of closedTime (i.e. outcome known)
df,_=build(load('markets_confirm.csv'),7)
mm=load("markets_confirm.csv").drop_duplicates("cid").set_index("cid")
cl=df.cid.map(mm.clt)
tgt=df.end-pd.Timedelta(days=7)
print('H7 kept: share where closedTime < endDate-7d+1d (resolved ~at entry)',((cl-tgt).dt.total_seconds()/86400<1).mean(), ' closed before end by >7d?',((df.end-cl).dt.total_seconds()/86400>7).mean())
# P1 excluding markets that closed within 3 days of entry
for H in (30,7):
    df,_=build(load('markets_confirm.csv'),H);cl=df.cid.map(mm.clt);tgt=df.end-pd.Timedelta(days=H)
    ok=(cl-tgt).dt.total_seconds()/86400>3
    for rule in('P1','P2'):
        s=run(df[ok],rule,.01);print('CONFIRM H',H,rule,'excluding closed<3d after entry',{k:round(float(v),3) for k,v in summ(s).items()})
