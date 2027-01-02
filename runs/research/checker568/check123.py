"""Checker 568, parts 1-3 and 5. Does not import the runner: pulls functions out by AST."""
import ast, os, sys, itertools, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
CUR, PROP = "src/ig_daily_books.py", "runs/research/checker568/proposal/ig_daily_books.py"
def funcs(path, names):
    src = open(path).read(); tree = ast.parse(src); ns = {"np": np, "pd": pd, "os": os}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in names: exec(compile(ast.Module([n], []), path, "exec"), ns)
    return ns, tree, src
nc, tc, sc = funcs(CUR, ("rsi", "add_ind", "con_sleeves")); npr, tp, sp = funcs(PROP, ("rsi", "add_ind", "con_sleeves"))
# --- static: every top-level node identical except con_sleeves and con_close
dif = [getattr(a, "name", type(a).__name__) for a, b in zip(tc.body, tp.body) if ast.dump(a) != ast.dump(b)]
print("top-level nodes:", len(tc.body), len(tp.body), "differing:", dif)
lc, lp = sc.splitlines(), sp.splitlines()
import difflib
d = [x for x in difflib.unified_diff(lc, lp, lineterm="", n=0) if x[:1] in "+-" and x[:3] not in ("+++", "---")]
print("diff lines: removed", sum(x[0] == "-" for x in d), "added", sum(x[0] == "+" for x in d))
calls = [(n.lineno, ast.unparse(n)) for n in ast.walk(tp) if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", None)) == "con_sleeves"]
print("con_sleeves calls in proposal:", calls)
print("names 'con_sleeves' anywhere (incl. aliasing):", [(n.lineno) for n in ast.walk(tp) if isinstance(n, ast.Name) and n.id == "con_sleeves"])
print("assignments to LIVE:", [(n.lineno, ast.unparse(n)) for n in ast.walk(tp) if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and any(isinstance(t, ast.Name) and t.id == "LIVE" for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))], "| global LIVE:", [n.lineno for n in ast.walk(tp) if isinstance(n, ast.Global) and "LIVE" in n.names])
# --- the flag expression, evaluated in every combination
call = [n for n in ast.walk(tp) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "con_sleeves"][0]
kw = {k.arg: k.value for k in call.keywords}; expr = compile(ast.Expression(kw["mdd"]), "x", "eval"); print("mdd expr:", ast.unparse(kw["mdd"]))
bad = []; onfor = []
for LIVE, name, env in itertools.product((True, False), ("NQ", "US500", "WALLST", "DAX", "FTSE", "RUT", "GOLD", "nq"), (None, "", "1", "0", "true", " 1", "1 ", "yes", "TRUE", "on")):
    os.environ.pop("IG_CON_MDD", None)
    if env is not None: os.environ["IG_CON_MDD"] = env
    v = eval(expr, {"LIVE": LIVE, "name": name, "os": os})
    if LIVE and v is not False: bad.append((LIVE, name, env, v))
    if v: onfor.append((LIVE, name, env))
os.environ.pop("IG_CON_MDD", None)
print("live combos where mdd is not False:", bad, "| combos where mdd True:", onfor)
# --- data, loaded the way the runner's local() does
def local(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True).tz_convert(None).normalize()
    return d[~d.index.duplicated(keep="last")][["open", "high", "low", "close"]].astype(float)
N = 1500
def myrule(c):
    """My own Multiple Days Down walk over the WHOLE history: returns in-trade flag after each close."""
    c = list(c); out = []; inn = False
    for i in range(len(c)):
        ok5 = i >= 4 and all(x == x for x in c[i - 4:i + 1]); m5 = sum(c[i - 4:i + 1]) / 5 if ok5 else None
        downs = sum(1 for j in range(i - 4, i + 1) if j >= 1 and c[j] < c[j - 1]) if i >= 5 else 0
        if inn:
            if ok5 and c[i] > m5: inn = False
        elif ok5 and i >= 5 and downs >= 4 and c[i] < m5: inn = True
        out.append(inn)
    return out
tot = 0; mism = {"A": 0, "B": 0, "C": 0, "D": 0}
for f in ("NDX", "SPX", "DJI", "DAX", "FTSE", "RUT", "N225", "CAC"):
    h = local(f); h = h.dropna(subset=["high", "low", "close"]); mine = myrule(h.close.values); six = 0; mdo = 0
    for tail in (None, 750):   # whole local history, and a Yahoo-like 3-year (750-bar) frame
        for e in range(len(h) - N + 1, len(h) + 1):
            d = h.iloc[:e] if tail is None else h.iloc[max(0, e - tail):e]
            d = d.copy(); d.iloc[-1, d.columns.get_loc("open")] = np.nan   # the runner's today bar has no open
            a = nc["con_sleeves"](d); b = npr["con_sleeves"](d); b2 = npr["con_sleeves"](d, mdd=False); c6 = npr["con_sleeves"](d, mdd=True); tot += 1
            if a != b: mism["A"] += 1                 # default arg vs current
            if a != b2: mism["B"] += 1                # mdd=False vs current
            if [x for x in c6 if x != "Multiple Days Down"] != a: mism["C"] += 1   # the five are untouched by the flag, order kept
            if tail is None:
                six += "Multiple Days Down" in c6; mdo += c6 == ["Multiple Days Down"]
                if ("Multiple Days Down" in c6) != mine[e - 1]: mism["D"] += 1; print("  RULE MISMATCH", f, h.index[e - 1].date(), c6, mine[e - 1])
            else:
                if ("Multiple Days Down" in c6) != mine[e - 1]: mism["D"] += 1; print("  RULE MISMATCH (750 frame)", f, h.index[e - 1].date(), c6, mine[e - 1])
    # longest run of closes not above the 5-day mean (what the 400-bar walk would need to go wrong)
    x = ~(h.close > h.close.rolling(5).mean()); run = (x.groupby((~x).cumsum()).cumsum()).max()
    print(f"{f}: {N} end dates {h.index[len(h) - N].date()}..{h.index[-1].date()}; MDD vote on at {six} closes, on ALONE at {mdo}; longest run of closes not above 5-day mean in whole file: {int(run)} bars")
print("frames compared:", tot, "mismatches:", mism)
# --- crash paths
full = local("NDX")
for n in (0, 1, 2, 3, 4, 5, 6, 7, 199, 200, 201, 400, 401):
    d = full.iloc[:n].copy()
    for m in (False, True):
        try: r = npr["con_sleeves"](d, mdd=m); rc = nc["con_sleeves"](d) if not m else None
        except Exception as ex: r = f"EXC {type(ex).__name__}: {ex}"; rc = None
        if m is False:
            try: rc = nc["con_sleeves"](d)
            except Exception as ex: rc = f"EXC {type(ex).__name__}: {ex}"
        print(f"  rows={n} mdd={m}: {r}" + (f" | current: {rc}" if not m else ""))
for label, mut in (("NaN close mid-frame", lambda d: d.__setitem__("close", d.close.where(np.arange(len(d)) != len(d) - 3))), ("NaN last close", lambda d: d.__setitem__("close", d.close.where(np.arange(len(d)) != len(d) - 1))),
                   ("all-NaN close", lambda d: d.__setitem__("close", np.nan)), ("NaN first 10 closes", lambda d: d.__setitem__("close", d.close.where(np.arange(len(d)) >= 10))), ("add_ind columns present", lambda d: npr["add_ind"](d))):
    d = full.iloc[-800:].copy(); mut(d)
    try: print(f"  {label}: mdd=True -> {npr['con_sleeves'](d, mdd=True)} ; mdd=False -> {npr['con_sleeves'](d, mdd=False)} ; current -> {nc['con_sleeves'](d)}")
    except Exception as ex: print(f"  {label}: EXC {type(ex).__name__}: {ex}")
