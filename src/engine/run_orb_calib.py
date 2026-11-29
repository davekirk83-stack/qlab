"""Doc 287 calibration: reproduce Zarattini-Aziz 5-min ORB on QQQ with the engine. Usage: python run_orb_calib.py FILE BAR_MIN [start end]"""
import sys, os, pandas as pd, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "strategies"))
from core import Engine, Instrument, stats; from orb import ORB; import data_gate as G
f, bm = sys.argv[1], int(sys.argv[2]); x = pd.read_csv(f, index_col=0, parse_dates=True); x.index = pd.to_datetime(x.index, utc=True)
if len(sys.argv) > 4: x = x[(x.index >= sys.argv[3]) & (x.index < sys.argv[4])]
print("data gate:", {k: v for k, v in G.audit(x, "XNYS", bm).items() if k in ("sessions_expected", "sessions_present", "missing_share", "thin_share", "bar_coverage")})
inst = Instrument("QQQ", "XNYS", commission_per_unit=0.0005)
R = Engine(x, inst, ORB(5, 10.0, 0.01, bm), equity0=25000, max_leverage=4.0).run(); T = R["trades"]
print(R["stats"]); print("by year R/trade:", T.groupby(pd.DatetimeIndex(T.exit_t).year).R.agg(["count", "mean"]).round(3).to_dict("index"))
print("exits:", T.why.value_counts().to_dict())
