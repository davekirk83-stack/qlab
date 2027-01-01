import sys; sys.dont_write_bytecode = True
from lib import *
for n in SYM:
    t, o, h, l, c = load(n); print(n, len(t), pd.Timestamp(t[0], unit="s"), pd.Timestamp(t[-1], unit="s"), "min", c.min(), "max", c.max(), flush=True)
