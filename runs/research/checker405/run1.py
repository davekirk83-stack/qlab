from chk import *
c=spx(); print("daily",c.index[0],c.index[-1],len(c)); print("obs per year early:",c.groupby(c.index.year).size().loc[1928:1952].to_dict())
m,F,V,ld=flags(c); print("months",m.index[0],m.index[-1],"last days",ld.iloc[-2:].tolist())
print("first valid:",{k:str(V.index[V[k]][0]) for k in V})
cnt=F.sum(axis=1); r=m.pct_change()
rules={"HOLD":pd.Series(False,index=m.index),"F1":F.F1,"MAJ4":cnt>=4}
for k in F: rules[k+" alone"]=F[k]
for k in range(1,7): rules[f"k>={k}"]=cnt>=k
eras=[("1950-01","2026-11"),("1950-01","1979-12"),("1980-01","1999-12"),("2000-01","2012-12"),("2013-01","2026-11")]
res={}
for n,b in rules.items():
    ret,pos,sw=follow(m,b); res[n]=(ret,pos,sw)
    print(f"{n:10s}", " | ".join(f"{a[:4]}-{e[:4]}: "+fmt(stats(win(ret,a,e),pos,sw)) for a,e in eras[:1]))
print("ERAS")
for n in ["HOLD","F1","MAJ4"]:
    print(n," | ".join(f"{a[:4]}-{e[:4]} {stats(win(res[n][0],a,e))['g']:+.1f}/{stats(win(res[n][0],a,e))['dd']:.0f}" for a,e in eras[1:]))
# forward 12m after reads
f12=m.shift(-12)/m-1
for n in ["F1","MAJ4"]:
    b=win(rules[n],"1949-12","2026-10"); f=f12.reindex(b.index)
    print(n,"next12 bull %.1f bear %.1f"%(f[~b].mean()*100,f[b].mean()*100), "next1m bull %.2f bear %.2f"%(r.shift(-1).reindex(b.index)[~b].mean()*100,r.shift(-1).reindex(b.index)[b].mean()*100))
# bear table: month-end peak-to-trough falls >=20% since 1950
def bears(m,start):
    s=m[m.index>=pd.Period(start,"M")]; out=[]; pk=s.index[0]; tr=pk; inb=False
    for t in s.index:
        if not inb:
            if s[t]>=s[pk]: pk=t; tr=t
            elif s[t]<s[tr]: tr=t
            if s[tr]/s[pk]-1<=-0.2: inb=True
        if inb:
            if s[t]<s[tr]: tr=t
            if s[t]/s[tr]-1>=0.2 or t==s.index[-1]:
                out.append((pk,tr)); inb=False; pk=t; tr=t
    return out
def seg(ret,a,b): x=ret[(ret.index>a)&(ret.index<=b)]; return ((1+x).prod()-1)*100
B=bears(m,"1949-12"); rows=[]
for pk,tr in B:
    row=[str(pk),str(tr)]
    for n in ["HOLD","F1","MAJ4"]: row+= [seg(res[n][0],pk,tr), seg(res[n][0],tr,tr+12)]
    rows.append(row); print(row[0],row[1]," ".join(f"{x:+.0f}" for x in row[2:]))
A=np.array([r_[2:] for r_ in rows],float).mean(0); print("avg",A.round(1),"avoided F1 %.0f%% MAJ %.0f%%"%(100*(1-A[2]/A[0]),100*(1-A[4]/A[0])))
# decades MAJ v F1
print("DECADES g/dd  HOLD | F1 | MAJ")
w=[0,0]
for y in list(range(1950,2020,10))+[2020]:
    a,e=f"{y}-01",f"{min(y+9,2026)}-12"; s=[stats(win(res[n][0],a,e)) for n in ["HOLD","F1","MAJ4"]]
    w[0]+=s[2]['g']>s[1]['g']; w[1]+=s[2]['dd']>s[1]['dd']+1e-9
    print(y," | ".join(f"{x['g']:+.1f}/{x['dd']:.0f}" for x in s), "eqdd" if abs(s[2]['dd']-s[1]['dd'])<1e-9 else "")
print("MAJ beats F1 growth in",w[0],"dd in",w[1])
# block bootstrap of monthly returns difference (24m blocks)
rng=np.random.default_rng(1); a=win(res["MAJ4"][0],"1950-01","2026-11").values; b=win(res["F1"][0],"1950-01","2026-11").values; h=win(res["HOLD"][0],"1950-01","2026-11").values; n=len(a); L=24
def dd(x): e=np.concatenate([[1],np.cumprod(1+x)]); return (e/np.maximum.accumulate(e)-1).min()
wins=[0,0,0,0]; N=2000
for i in range(N):
    idx=np.concatenate([np.arange(s,s+L)%n for s in rng.integers(0,n,n//L+1)])[:n]
    ga,gb,gh=[np.prod(1+x[idx]) for x in (a,b,h)]; da,db,dh=[dd(x[idx]) for x in (a,b,h)]
    wins[0]+=ga>gb; wins[1]+=da>db; wins[2]+=(ga**(12/n)-1)/abs(da)>(gb**(12/n)-1)/abs(db); wins[3]+=(ga**(12/n)-1)/abs(da)>(gh**(12/n)-1)/abs(dh)
print("bootstrap: MAJ>F1 growth %.0f%%, shallower dd %.0f%%, score %.0f%%; MAJ score>HOLD %.0f%%"%tuple(100*np.array(wins)/N))
# 1929-49
print("PRE-1950")
for a,e in [("1929-03","1949-12"),("1934-02","1949-12"),("1929-09","1932-06"),("1937-03","1938-03")]:
    print(a,e," | ".join(f"{n} "+fmt(stats(win(res[n][0],a,e),res[n][1],res[n][2])) for n in ["HOLD","F1","MAJ4","k>=3"]))
# MAJ with only valid flags pre-1934: F6 missing
print(pd.concat([cnt,F.astype(int)],axis=1).loc["1929-06":"1930-06"].to_string())
# current
print("LAST complete month",m.index[-1],F.iloc[-1].astype(int).to_dict(),"count",cnt.iloc[-1])
m2,F2,V2,ld2=flags(c,drop_partial=False); print("as of",ld2.iloc[-1],F2.iloc[-1].astype(int).to_dict(),"count",F2.iloc[-1].sum(), "close",m2.iloc[-1])
print(pd.concat([cnt,F.astype(int)],axis=1).tail(14).to_string())
import pickle; pickle.dump((m,F,res,rules),open("s.pkl","wb"))
