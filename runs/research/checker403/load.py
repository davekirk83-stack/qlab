import pandas as pd, glob, sys
D="/home/claude/qlab/data_dukas/"
M={"NQ":"USATECHIDXUSD","SP":"USA500IDXUSD","DJ":"USA30IDXUSD","DAX":"DEUIDXEUR"}
for k,s in M.items():
    fs=sorted(glob.glob(D+s+"_*1m.csv.gz"))
    fs=[f for f in fs if f.split(s+"_")[1] in ("1m.csv.gz","fill_1m.csv.gz") or f.split(s+"_")[1][:4].isdigit()]
    print(k,[f.split("/")[-1] for f in fs])
    d=pd.concat([pd.read_csv(f,usecols=["ts","open","high","low","close"],parse_dates=["ts"]) for f in fs])
    d=d.drop_duplicates("ts").sort_values("ts").set_index("ts")
    d.to_pickle(f"{k}_1m.pkl")
    print(k,len(d),d.index[0],d.index[-1])
    for tf in ["1h","4h","1D"]:
        b=d.resample(tf,label="left",closed="left").agg({"open":"first","high":"max","low":"min","close":"last"}).dropna()
        b.to_pickle(f"{k}_{tf}.pkl"); print(tf,len(b), "weekend bars",(b.index.dayofweek==5).sum())
