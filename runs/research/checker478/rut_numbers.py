import json, io, pandas as pd
def L(f):
    j=json.load(open(f)); d=pd.read_csv(io.StringIO(j['ledger'])); return j,d
ja,a=L('/home/claude/demo_rut.json'); jb,b=L('/home/claude/demo_on2.json')
for nm,(j,d) in {"rut":(ja,a),"on2":(jb,b)}.items():
    print(nm, "rows",len(d),"total £%.2f"%d.pnl_gbp.sum(), "stops",j['stops_hit'],"fails",j['fails'],"open",len(j['open_at_end']), "books", j['books'])
print("non-RUT total in rut run £%.2f"%a[a.market!="RUT"].pnl_gbp.sum(), " RUT £%.2f"%a[a.market=="RUT"].pnl_gbp.sum())
r=a[a.market=="RUT"].copy(); r["ret"]=(r.exit-r.entry)/r.entry*100
print(r.groupby("book").agg(n=("ret","size"),mean=("ret","mean"),med=("ret","median"),mn=("ret","min"),pnl=("pnl_gbp","sum"),win=("ret",lambda x:(x>0).mean()),days=("days","mean")))
print(r.groupby(["book","why"]).size())
print("books trading RUT:", sorted(r.book.unique()))
print(r.sort_values("ret").head(6).to_string())
# orders on RUT
o=[x for x in ja['orders'] if x[2]=="RUT"]; print("RUT orders",len(o)); import collections
print(collections.Counter(x[4] for x in o).most_common(8)); print(collections.Counter(x[1] for x in o))
# by book x market other markets diff
x=a[a.market!="RUT"].groupby("book").pnl_gbp.agg(["size","sum"]).join(b.groupby("book").pnl_gbp.agg(["size","sum"]),lsuffix="_rut",rsuffix="_base"); x["d"]=x.sum_rut-x.sum_base; print(x.round(2))
# identical trades? compare (closed,book,market,entered,entry,exit)
ka=set(map(tuple,a[a.market!="RUT"][["closed","book","market","entered","entry","exit"]].values)); kb=set(map(tuple,b[["closed","book","market","entered","entry","exit"]].values))
print("non-RUT trades only in rut run",len(ka-kb),"only in base",len(kb-ka),"common",len(ka&kb))
r.to_csv("runs/research/checker478/rut_rows.csv",index=False)
# by year
r["y"]=r.closed.str[:4]; print(r.groupby(["y"]).pnl_gbp.sum().round(1).to_dict())
h=r[r.entered<"2023-01-01"]; print("half split mean ret by book first/second:"); print(r.assign(half=(r.entered>="2023-01-01")).groupby(["book","half"]).ret.agg(["size","mean"]).round(3))
