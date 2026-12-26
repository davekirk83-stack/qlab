"""Checker 465: load the signal + price arrays the same way the original does (exec faithful.py text up to 'rows = []'), cache to npz.
usage: python3 load.py <cwd: /home/claude/longnq or /home/claude/ignq> <out.npz>"""
import sys, os, numpy as np
cwd, out = sys.argv[1], sys.argv[2]; os.chdir(cwd)
src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); ns = {}; exec(src[:src.index("\nrows = []")], ns)
b = ns["b"]; sp = b.spread.fillna(b.spread.median()).values
np.savez(out, SIG=ns["SIG_LIVE"], m=np.asarray(ns["m"]), O=ns["O"], H=ns["H"], L=ns["L"], C=ns["C"], A=ns["A"], cost=ns["cost"], T=np.asarray(ns["T"]), SP=sp,
         IDX=ns["IDX"].tz_convert("America/New_York").tz_localize(None).values.astype("datetime64[s]"))
print("saved", out, ns["N"])
