"""Audit every intraday dataset we hold against its exchange calendar (doc 287). Output runs/research/data_audit.csv + missing-day lists."""
import sys, os, glob, json, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import data_gate as G
CAL = {"USA500IDXUSD": "XNYS", "USATECHIDXUSD": "XNYS", "USA30IDXUSD": "XNYS", "USSC2000IDXUSD": "XNYS", "DEUIDXEUR": "XETR", "GBRIDXGBP": "XLON",
       "FRAIDXEUR": "XPAR", "JPNIDXJPY": "XTKS", "AUSIDXAUD": "XASX", "HKGIDXHKD": "XHKG", "XAUUSD": "24/5", "XAGUSD": "24/5", "LIGHTCMDUSD": "24/5",
       "BRENTCMDUSD": "24/5", "EURUSD": "24/5", "GBPUSD": "24/5", "USDJPY": "24/5", "AUDUSD": "24/5", "BTCUSD": "24/7"}
def load(fs):
    x = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in fs]); x = x[~x.index.duplicated(keep="last")].sort_index()
    x.index = pd.to_datetime(x.index, utc=True); return x
rows = []; miss = {}
for k, cal in CAL.items():
    fs = sorted(glob.glob(f"data_dukas/{k}_1m.csv.gz") + glob.glob(f"data_dukas/{k}_20[0-9][0-9]_1m.csv.gz") + glob.glob(f"data_dukas/{k}_fill_1m.csv.gz"))
    if not fs: continue
    a = G.audit(load(fs), cal, 1, "2020-01-02", "2026-11-26"); miss[k] = [str(d) for d in a["missing_days"] + a["thin_days"]]
    rows.append(dict(data=f"dukas {k}", **{kk: a[kk] for kk in ("cal", "sessions_expected", "sessions_present", "missing_share", "thin_share", "bar_coverage")})); print(rows[-1], flush=True)
fs = sorted(glob.glob("data_nq_cache/nq_5m_20*_h*.csv.gz") + glob.glob("data_nq_cache/nq_5m_20[0-9][0-9]_[01][0-9].csv.gz")) + ["data_nq_cache/nq_5m.csv"]
a = G.audit(load(fs), "XNYS", 5, "2020-01-02", "2026-11-26"); miss["NQ_5m"] = [str(d) for d in a["missing_days"] + a["thin_days"]]
rows.append(dict(data="NQ 5m (Dukascopy ticks)", **{kk: a[kk] for kk in ("cal", "sessions_expected", "sessions_present", "missing_share", "thin_share", "bar_coverage")})); print(rows[-1], a["per_year"])
for f in sorted(glob.glob("data_alpaca/*_5m.csv.gz")):
    a = G.audit(load([f]), "XNYS", 5); s = os.path.basename(f)
    rows.append(dict(data=f"alpaca {s}", **{kk: a[kk] for kk in ("cal", "sessions_expected", "sessions_present", "missing_share", "thin_share", "bar_coverage")})); print(rows[-1])
pd.DataFrame(rows).to_csv("runs/research/data_audit.csv", index=False); json.dump(miss, open("runs/research/data_missing_days.json", "w"))
