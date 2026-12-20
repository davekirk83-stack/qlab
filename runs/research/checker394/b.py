import pickle
from lib import *
B=pickle.load(open("bars.pkl","rb"))
Q=(18*60+15,6*60,6*60)
print("== A1 opposite direction (momentum), zero cost, and DST-wrong (fixed UTC-5) check")
fl=[];utc=[]
for p in ALL:
    b=B[p]; fl.append(run_rsi(b,*Q,flip=True).assign(p=p))
    b2=b.copy(); u=b2.index.tz_convert("Etc/GMT+5"); b2["nymin"]=u.hour*60+u.minute; utc.append(run_rsi(b2,*Q).assign(p=p))
fl=pd.concat(fl); utc=pd.concat(utc)
summ(fl[fl.p.isin(COUNT)],"COUNTED A1 flipped zero"); summ(fl,"ALL8 A1 flipped zero"); summ(utc[utc.p.isin(COUNT)],"COUNTED A1 zero fixedEST")
print("== B")
def bt(p,s,e,usd_long,wds):
    df,ny=load(p); m=df.nymin.values
    d=pd.DataFrame({"o":df.mo.values,"half":df.half.values,"m":m,"date":ny.date,"wd":ny.weekday},index=df.index)
    en=d[d.m==s].drop_duplicates("date").set_index("date"); ex=d[d.m==e].drop_duplicates("date").set_index("date")
    rows=[]
    for dt,r in en.iterrows():
        if r.wd not in wds: continue
        xd=dt+pd.Timedelta(days=1) if e<s else dt
        if xd not in ex.index: continue
        x=ex.loc[xd]
        pairdir=(1 if p.startswith("USD") else -1)*(1 if usd_long else -1)
        g=pairdir*(x.o/r.o-1); c=(r.half/r.o+x.half/x.o)
        rows.append((dt.year,g,g-c,r.wd))
    return pd.DataFrame(rows,columns=["year","ret","retc","wd"])
R1={};R2={}
for p in ["EURUSD","GBPUSD","USDCHF","AUDUSD","USDJPY"]:
    R1[p]=bt(p,18*60+15,8*60+30,True,(6,0,1,2,3)); R2[p]=bt(p,8*60+30,16*60+45,False,(0,1,2,3,4))
    summ(R1[p],p+" B1 zero"); summ(R1[p].assign(ret=R1[p].retc),p+" B1 IG"); summ(R2[p],p+" B2 zero"); summ(R2[p].assign(ret=R2[p].retc),p+" B2 IG")
CB=["EURUSD","GBPUSD","USDCHF","AUDUSD"]
for nm,R in(("B1",R1),("B2",R2)):
    c=pd.concat([R[p] for p in CB]); a=pd.concat(R.values())
    summ(c,"COUNTED4 "+nm+" zero"); summ(c.assign(ret=c.retc),"COUNTED4 "+nm+" IG"); summ(a,"5 incl JPY "+nm+" zero")
    summ(c[c.wd!=6],"COUNTED4 "+nm+" zero exSun")
print("== hour scan, counted pairs, zero cost")
for hold,lab in((0,"flat at window end"),(240,"flat 4h after window end")):
  rows=[]
  for hh in range(24):
    s=hh*60; e=(s+120)%1440; f=(e+hold)%1440
    r=pd.concat([run_rsi(B[p],s,e,f) for p in COUNT]); r["P"]=per(r.year); g=r.groupby("P").ret.mean()*1e4
    rows.append((hh,len(r),r.ret.mean()*1e4,g["P1"],g["P2"],g["P3"],r.ret.mean()/r.ret.std()*np.sqrt(len(r))))
  print(lab); print(pd.DataFrame(rows,columns=["NYhour","n","bp","P1","P2","P3","t"]).round(2).to_string(index=False),flush=True)
