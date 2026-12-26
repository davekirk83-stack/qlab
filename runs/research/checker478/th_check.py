import os, sys, importlib.util, tempfile, subprocess
sys.dont_write_bytecode = True
ROOT="/home/claude/qlab"; os.chdir(ROOT); sys.path.insert(0, ROOT+"/src")
os.environ["IG_OUT"]=tempfile.mkdtemp(); os.environ["IG_MODE"]="demo"; os.environ["IG_RUSSELL"]="1"
spec=importlib.util.spec_from_file_location("m", ROOT+"/src/ig_daily_books.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("RUT_ON", m.RUT_ON, list(m.MKT), {k:v for k,v in m.BOOKS.items() if "RUT" in v})
d=m.add_ind(m.local("RUT")); d=d[d.index>="2019-01-01"]
import inspect; e=m.entries(d,"RSI4L","RUT") if "mkt" in inspect.signature(m.entries).parameters else m.entries(d,"RSI4L"); up=d.close>d.ma200
print("runner RSI4L flags on RUT:", int(e.sum()), " up&r4<35:", int((up&(d.r4<35)).sum()), " up&r4<25:", int((up&(d.r4<25)).sum()))
print("IBS_TH", {n:m.IBS_TH(n) for n in m.MKT})
