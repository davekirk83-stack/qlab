import warnings; warnings.filterwarnings("ignore")
from base import *
import itertools, sys
rng=np.random.default_rng(406)
def al(s,idx): return s.reindex(idx.union(s.index)).ffill().reindex(idx)
# ---- stock library (21)
L=pd.DataFrame(index=c.index); ma=lambda n:c.rolling(n).mean()
L["a200"]=tri(c>ma(200),c<=ma(200)); L["50v200"]=tri(ma(50)>ma(200),ma(50)<=ma(200)); L["m12"]=V.mom12; L["m3"]=tri(c>c.shift(63),c<=c.shift(63))
mac_=c.ewm(span=12).mean()-c.ewm(span=26).mean(); L["macd"]=tri(mac_>mac_.ewm(span=9).mean(),mac_<=mac_.ewm(span=9).mean()); L["hi52"]=tri(c>0.95*c.rolling(252).max(),c<0.85*c.rolling(252).max())
L["rsi2"]=V.rsi2; r14s=rsi(c,14); L["rsi14"]=tri(r14s<30,r14s>70); sd=c.rolling(20).std(); L["boll"]=tri(c<ma(20)-2*sd,c>ma(20)+2*sd); m5=c/c.shift(5)-1; L["m5"]=tri(m5<-0.03,m5>0.03)
L["vix"]=V.vix; vxv=mac("VXVCLS"); L["term"]=tri(vx>vxv,vx<0.85*vxv).where(vxv.notna(),0); L["vix20"]=tri(vx>1.2*vx.rolling(20).mean(),vx<0.85*vx.rolling(20).mean())
L["b200"]=-V.breadth_rev
import glob,os
p="b50.pkl"
if os.path.exists(p): b50=pd.read_pickle(p)
else:
    ab={}
    for f in glob.glob(R+"data_stocks/*.csv.gz"):
        if ".L." in os.path.basename(f): continue
        d=pd.read_csv(f,usecols=["Date","Close"],index_col=0,parse_dates=True).Close.dropna(); m_=d.rolling(50).mean(); ab[f]=(d>m_).astype(float).where(m_.notna())
    b50=pd.DataFrame(ab).sort_index().mean(axis=1); b50.to_pickle(p)
b50=b50.reindex(c.index).ffill(); L["wash"]=tri(b50<0.2,b50>0.8); L["thrust"]=tri(b50-b50.shift(10)>0.3,b50-b50.shift(10)<-0.3)
cr=mac("BAA10Y"); L["credit"]=tri(cr<cr.shift(65),cr>=cr.shift(65)); L["curve"]=-V.curve_rev; y10=mac("DGS10"); L["y10"]=tri(y10<y10.shift(65),y10>=y10.shift(65)); L["liq"]=V.netliq; L["season"]=pd.Series(np.where(c.index.month.isin([11,12,1,2,3,4]),1.0,-1.0),index=c.index)
L=L.fillna(0)
# ---- btc library
ba=lambda n:bc.rolling(n).mean(); K=pd.DataFrame(index=bc.index)
K["a200"]=tri(bc>ba(200),bc<=ba(200)); K["50v200"]=tri(ba(50)>ba(200),ba(50)<=ba(200)); K["a140"]=tri(bc>ba(140),bc<=ba(140))
for n in (7,30,90): K[f"m{n}"]=tri(bc>bc.shift(n),bc<=bc.shift(n))
mb=bc.ewm(span=12).mean()-bc.ewm(span=26).mean(); K["macd"]=tri(mb>mb.ewm(span=9).mean(),mb<=mb.ewm(span=9).mean()); K["hi"]=B.near_high; K["rsi14"]=-B.rsi14_rev
sdb=bc.rolling(20).std(); K["boll"]=tri(bc<ba(20)-2*sdb,bc>ba(20)+2*sdb); my=bc/ba(200); K["mayer"]=tri(my<0.8,my>2.4); b7=bc/bc.shift(7)-1; K["mv7"]=tri(b7<-0.1,b7>0.1)
rv=np.log(bc).diff().rolling(30).std(); K["rvol"]=tri(rv<rv.rolling(365).quantile(0.2),rv>rv.rolling(365).quantile(0.8)); K["fund"]=B.funding; K["ndx"]=B.ndx_trend; K["vix"]=-B.vix_rev
eu=ld("EURUSD").close; eut=tri(eu>eu.rolling(100).mean(),eu<=eu.rolling(100).mean()).shift(1); K["usd"]=al(eut,bc.index)
eth=ld("ETH").close; eb=(eth/bc.reindex(eth.index)); K["ethbtc"]=al(tri(eb>eb.rolling(50).mean(),eb<=eb.rolling(50).mean()),bc.index)
go=ld("GOLD").close; K["gold"]=al(tri(go>go.rolling(100).mean(),go<=go.rolling(100).mean()).shift(1),bc.index)
K=K.fillna(0)
def nw_fast(S,y,Lg):
    x=S-S.mean(); den=(x**2).sum()
    if den==0: return -9
    b=(x*(y-y.mean())).sum()/den; u=x*(y-y.mean()-b*x); s=(u*u).sum()
    for l in range(1,Lg+1): s+=2*(1-l/(Lg+1))*(u[l:]*u[:-l]).sum()
    return b/(np.sqrt(max(s,1e-30))/den)
def prep(X):
    n=X.shape[1]; return {k:np.array(list(itertools.combinations(range(n),k))) for k in range(1,6)}
def search(X,y,Lg,combos,ntop=60):
    # directions set on window by single-vote slope sign
    yc=y-y.mean(); sg=np.sign((X-X.mean(0)).T@yc); sg[sg==0]=1; Xs=(X*sg).astype(np.float32); best={}; bestidx={}
    for k,idx in combos.items():
        plain=np.empty(len(idx))
        for i in range(0,len(idx),4000):
            S=Xs[:,idx[i:i+4000]].sum(axis=2); S=S-S.mean(0); den=np.sqrt((S**2).sum(0)); den[den==0]=np.inf; plain[i:i+4000]=(S.T@yc)/den
        top=np.argsort(-plain)[:ntop]; ts=[nw_fast(Xs[:,idx[j]].sum(axis=1).astype(float),y,Lg) for j in top]; j=int(np.argmax(ts)); best[k]=ts[j]; bestidx[k]=idx[top[j]]
    return best,bestidx,sg
def run(tag,Lib,f,a,b,Lg,ndraw):
    w=Lib.loc[a:b]; ff=f.reindex(w.index); m=ff.notna(); w=w[m]; y=ff[m].values; use=[k for k in w if (w[k]!=0).sum()>=150]; X=w[use].values.astype(float); combos=prep(X); nsub=sum(len(v) for v in combos.values())
    real,ridx,sg=search(X,y,Lg,combos); print(f"\n{tag}: {len(use)} votes, {nsub} subsets, {len(y)} days (~{len(y)/Lg:.0f} independent months)"); print("  REAL best fitted t by size:",{k:round(v,2) for k,v in real.items()}, "| best4:",[use[i]+("" if sg[i]>0 else "(rev)") for i in ridx[4]])
    null=[]
    for d in range(ndraw):
        sh=rng.integers(3*Lg,len(y)-3*Lg); ys=np.roll(y,sh); bst,_,_=search(X,ys,Lg,combos); null.append([bst[k] for k in range(1,6)])
    null=np.array(null); mx=null.max(1)
    print("  NULL (returns circularly shifted, votes kept): best-of-search t by size: median",np.round(np.median(null,0),2),"95th",np.round(np.percentile(null,95,axis=0),2))
    print(f"  NULL best over all sizes: median {np.median(mx):.2f}, 5th {np.percentile(mx,5):.2f}, 95th {np.percentile(mx,95):.2f}, max {mx.max():.2f}; share of null draws >= real best4 {real[4]:.2f}: {(null[:,3]>=real[4]).mean():.2f}; share with max >= real max {max(real.values()):.2f}: {(mx>=max(real.values())).mean():.2f}")
    return null
which=sys.argv[1]; nd=int(sys.argv[2])
import time; t0=time.time()
if which=="s5": run("STOCKS 5y 2022-26",L,fs,"2022","2026",20,nd)
if which=="s20": run("STOCKS 20y 2006-26",L,fs,"2006","2026",20,nd)
if which=="b10": run("BTC 2017-26",K,fb,"2017","2026",28,nd)
if which=="b5": run("BTC 5y 2022-26",K,fb,"2022","2026",28,nd)
print("secs",time.time()-t0)
