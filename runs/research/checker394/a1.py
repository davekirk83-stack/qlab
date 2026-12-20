import pickle
from lib import *
B={}; res={}
for p in ALL:
    df,ny=load(p); b=bars15(df); B[p]=b; del df
    z=run_rsi(b,18*60+15,6*60,6*60,cost=False); c=run_rsi(b,18*60+15,6*60,6*60,cost=True); ns=run_rsi(b,18*60+15,6*60,6*60,stopk=0,cost=False)
    a0=run_rsi(b,6*60,14*60,14*60,cost=False)
    res[p]=(z,c,ns,a0)
    summ(z,p+" A1 zero"); summ(c,p+" A1 IG"); summ(ns,p+" A1 zero nostop"); summ(a0,p+" A0 zero 06-14")
    print("   exits",z.why.value_counts().to_dict(),"late flats >30min",(z.late>1800).sum(),"long/short mean bp",round(z[z.dir>0].ret.mean()*1e4,2),round(z[z.dir<0].ret.mean()*1e4,2),"avg IG cost bp",round((z.ret.mean()-c.ret.mean())*1e4,2))
pickle.dump(B,open("bars.pkl","wb"))
for k,name in enumerate(["A1 zero","A1 IG","A1 zero nostop","A0 zero"]):
    summ(pd.concat([res[p][k] for p in COUNT]),"COUNTED "+name); summ(pd.concat([res[p][k] for p in ALL]),"ALL8 "+name)
z=pd.concat([res[p][0] for p in COUNT]); summ(z[z.late<=1800],"COUNTED A1 zero ex-late")
