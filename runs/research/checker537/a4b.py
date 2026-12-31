import sys; sys.dont_write_bytecode = True
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("runs/research/checker537/a4.py").read().split("print(\"== runner-style")[0])
import pandas as pd
d = load("SPX")
A = trades(d, 35, True); B = trades(d, 35, False)
print(len(A), len(B)); print(A[A.g].assign(r=lambda x: (x.r*100).round(2)).to_string()); print(B[B.g].assign(r=lambda x: (x.r*100).round(2)).to_string())
