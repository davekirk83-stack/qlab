# checker 514: build 15m bars for all markets, cache as pickle
import glob, sys, os, numpy as np, pandas as pd
ROOT="/home/claude/qlab"; OUT=f"{ROOT}/runs/research/checker514/cache"
CR=["BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","BNBUSDT","DOGEUSDT","ADAUSDT","LINKUSDT","AVAXUSDT","LTCUSDT"]
DK=["USATECHIDXUSD","USA500IDXUSD","USA30IDXUSD","USSC2000IDXUSD","DEUIDXEUR","GBRIDXGBP","XAUUSD","XAGUSD","LIGHTCMDUSD","BRENTCMDUSD","FRAIDXEUR","JPNIDXJPY","AUSIDXAUD","HKGIDXHKD"]
AGG={"open":"first","high":"max","low":"min","close":"last","vol":"sum"}
for n in CR+DK:
    f=f"{OUT}/{n}.pkl"
    if os.path.exists(f): continue
    if n in CR:
        b=pd.read_csv(f"{ROOT}/data_binance/{n}_5m.csv.gz"); b.index=pd.to_datetime(b.t.round().astype("int64"),unit="ms",utc=True)
        b=b.rename(columns={"o":"open","h":"high","l":"low","c":"close","v":"vol"})
    else:
        fs=sorted(glob.glob(f"{ROOT}/data_dukas/{n}*1m.csv.gz")); b=pd.concat([pd.read_csv(x,index_col=0,parse_dates=True) for x in fs])
        b=b[b.index.dayofweek<5]; b.index=b.index.tz_localize("UTC")
    b=b[~b.index.duplicated()].sort_index(); b=b[b.index>="2019-09-01"]
    d=b[["open","high","low","close","vol"]].resample("15min").agg(AGG).dropna()
    d.to_pickle(f); print(n,len(d),d.index[0],d.index[-1],flush=True)
