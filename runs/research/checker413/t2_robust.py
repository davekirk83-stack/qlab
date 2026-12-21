import sys; sys.path.insert(0, "/home/claude/qlab/runs/research/checker413")
from lib2 import *
P = load_panels()
CELLS = {"indices": ["DIP","DIP_DN","LOW50","RSI14_30","RUN","HIGH50"], "shares": ["DIP","RUN","HIGH50","RSI14_70","LOW50","DIP_DN"],
         "commodities": ["DIP_DN","LOW50","RSI14_30","HIGH50","DIP"], "crypto": ["DIP","RUN","HIGH50","LOW50"]}
for cls, ks in CELLS.items():
    c = P[cls]; sg = signals(c); L5 = str(c.index[-1] - pd.DateOffset(years=5))[:10]
    print(f"\n===== {cls} =====  (t_naive = dates treated as independent; t_NW = Newey-West; t_month = clustered by calendar month)")
    Fs = {(h, d): fwd(c, h, d) for h in (1, 3, 5, 10) for d in (1, 2)}
    for k in ks:
        print(f"\n-- {k}")
        for d in (1, 2):
            for h in (1, 3, 5, 10):
                print(f" delay{d} h{h:2d}  {line(sg[k], Fs[(h,d)], L=2*h+5)}")
        for nm, a, b in [("2000-09", "2000-01-01", "2009-12-31"), ("2010-17", "2010-01-01", "2017-12-31"), ("2018-26", "2018-01-01", None), ("last5", L5, None)]:
            print(f" {nm:8s} h5 d1 {line(sg[k], Fs[(5,1)], L=15, start=a, end=b)}")
