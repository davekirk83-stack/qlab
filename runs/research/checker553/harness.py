"""Checker 553 harness: original src/ig_noise_engine.py vs proposal/ig_noise_engine.py, driven bar by bar with stubs.
Run from repo root: python3 -B runs/research/checker553/harness.py"""
import sys, os, io, json, types, tempfile, importlib.util, contextlib, datetime as dt, csv
import numpy as np, pandas as pd
import exchange_calendars as xc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ORIG = os.path.join(ROOT, "src", "ig_noise_engine.py")
PROP = os.path.join(ROOT, "runs", "research", "checker553", "proposal", "ig_noise_engine.py")
AMEND = os.path.join(ROOT, "runs", "research", "checker553", "ig_noise_engine_amended.py")
TZ = "America/New_York"; CAL = xc.get_calendar("XNYS"); EPIC = "EPIC.NQ"
CLOCK = [None]
_n = [0]


def load(path, live, flag):
    """Load an engine file as a fresh module with stub ig_mode / live_limits. flag None = env var unset."""
    out = tempfile.mkdtemp(prefix="chk553_")
    im = types.ModuleType("ig_mode"); im.OUT = out; im.LIVE = live
    ll = types.ModuleType("live_limits"); ll.engines = lambda k: ["Noise"]; ll.paused = lambda n: (False, "")
    sys.modules["ig_mode"] = im; sys.modules["live_limits"] = ll
    os.environ.pop("IG_NOISE_CLOSE_EARLY", None)
    if flag is not None: os.environ["IG_NOISE_CLOSE_EARLY"] = flag
    _n[0] += 1
    spec = importlib.util.spec_from_file_location(f"nm_{_n[0]}", path); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    os.environ.pop("IG_NOISE_CLOSE_EARLY", None)
    mod.utcnow = lambda: CLOCK[0]
    return mod, out


class Eng:
    def __init__(self, bars): self.mkt = {"NQ": dict(min=0.2, epic=EPIC, expiry="DFB")}; self.disabled = set(); self.epic2name = {EPIC: "NQ"}; self.bars5 = {"NQ": bars}
    def exit_levels(self, name, lst): return {x["deal_id"]: x["px"] * 0.985 for x in lst}


class Book:
    eq = 500.0
    def __init__(self, ev): self.ev = ev
    def day_ok(self): return True
    def cap(self, size, px, notional, mn): return size
    def add(self, gbp, who): self.ev.append(("beq.add", round(gbp, 2), who))


class IG:
    def __init__(self, ev, eng, fail_at=None): self.ev, self.eng, self.n, self.fail_at, self.open = ev, eng, 0, fail_at, set()
    def _px(self): return float(self.eng.bars5["NQ"].close.iloc[-1])
    def create_open_position(self, **k):
        self.n += 1; d = f"D{self.n}"; self.open.add(d); self.ev.append(("ig.open", ny_min(), k["direction"], k["size"], k["stop_level"]))
        return dict(dealStatus="ACCEPTED", dealId=d, level=self._px())
    def close_open_position(self, **k):
        if self.fail_at is not None and ny_min() == self.fail_at:
            self.ev.append(("ig.close FAILS", ny_min())); raise RuntimeError("simulated IG error")
        self.open.discard(k["deal_id"]); self.ev.append(("ig.close", ny_min(), k["direction"], k["size"])); return dict(level=self._px())
    def fetch_open_positions(self): return dict(positions=[dict(position=dict(dealId=d)) for d in sorted(self.open)])


def ny_min():
    t = pd.Timestamp(CLOCK[0]).tz_convert(TZ); return f"{t.hour:02d}:{t.minute:02d}"


def make_bars(day, shape):
    """Synthetic 5-min bars (UTC index = bar START): 20 prior NYSE sessions + the test day (09:00 NY to close+15 min)."""
    d = pd.Timestamp(day); sess = list(CAL.sessions_window(d, -21)); rows = []
    for s in sess:
        o = CAL.session_open(s); cl = CAL.session_close(s); today = s == d
        t = o - pd.Timedelta(minutes=30 if today else 0); end = cl + pd.Timedelta(minutes=15 if today else 0); k = 0
        while t < end:
            mins = (t - o).total_seconds() / 60; base = 20000.0
            if not today: px = base * (1 + 0.001 * np.sin(k / 7.0 + sess.index(s)))      # ~0.1% noise -> sigma ~ 0.06%
            else:
                frac = max(0.0, mins) / 390.0
                if shape == "up": px = base * (1 + 0.02 * frac + 0.004 * (mins >= 0))     # long from 10:00, held to the close
                elif shape == "down": px = base * (1 - 0.02 * frac - 0.004 * (mins >= 0)) # short from 10:00, held to the close
                elif shape == "flat": px = base                                            # never trades
                elif shape == "late":                                                      # entry only at the last decision (30 min before the close)
                    left = (cl - t).total_seconds() / 60; px = base * (1.01 if left <= 40 else 1.0)
                elif shape == "whip":                                                      # long at 10:00, stopped at 11:00, long again 12:00
                    px = base * (1.006 if 0 <= mins < 75 else 0.9995 if mins < 140 else 1.008 + 0.00001 * mins)
            rows.append((t, px, px * 1.0002, px * 0.9998, px)); t += pd.Timedelta(minutes=5); k += 1
    b = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close"]).set_index("ts"); b.index = b.index.tz_convert("UTC"); return b


def run(path, live, flag, day, shape, dry=True, skip=None, fail_at=None, force_pos=False, eoj_at=None):
    """Drive one whole day. Returns an event list: close() calls (NY bar-end minute, text), opens, IG calls, trade rows, final state."""
    ev = []; bars = make_bars(day, shape); d = pd.Timestamp(day).date()
    ny = bars.index.tz_convert(TZ); todays = bars[np.array(ny.date) == d]; hist = bars[np.array(ny.date) < d]
    CLOCK[0] = (todays.index[0]).to_pydatetime()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod, out = load(path, live, flag)
        eng = Eng(hist.copy()); ig = IG(ev, eng, fail_at); beq = Book(ev)
        e = mod.NoiseEngine(ig, "GBP", dry, None, eng, beq, lambda: 0.0, "NQ")
        oc, oo = e.close, e.open
        def close(how):
            had = bool(e.st.get("pos")); ev.append(("close()", ny_min(), how, "pos" if had else "no pos")); return oc(how)
        def open_(side, info, dday): ev.append(("open()", ny_min(), side)); return oo(side, info, dday)
        e.close, e.open = close, open_
        if force_pos:   # a position already open before the first bar (e.g. handed over), no entry logic needed
            e.st["pos"] = dict(deal_id="dry" if dry else "D0", side=1, px=20000.0, sz=0.2, day=str(d), t="2025-01-01T00:00:00+00:00"); ig.open.add("D0")
        for ts in todays.index:
            end = ts + pd.Timedelta(minutes=5); t = end.tz_convert(TZ); lab = f"{t.hour:02d}:{t.minute:02d}"
            eng.bars5["NQ"] = bars.loc[:ts]; CLOCK[0] = (end + pd.Timedelta(seconds=2)).to_pydatetime()
            if skip and lab in skip: continue
            if eoj_at and lab == eoj_at: ev.append(("end_of_job()", lab)); e.end_of_job(); break
            e.on_bar5(EPIC, dict(ts=ts.tz_localize(None) if shape == "flat" else ts))   # naive and tz-aware both exercised
            e.on_bar5("OTHER.EPIC", dict(ts=ts))
        ev.append(("final pos", json.dumps(e.st.get("pos"), sort_keys=True)))
        tr = os.path.join(out, "noise_trades.csv")
        if os.path.exists(tr):
            for r in list(csv.reader(open(tr)))[1:]: ev.append(("trade", r[1][11:16] + "Z", r[2], r[3], r[4], r[5], r[6], r[7], r[8]))
        ev.append(("state file", open(os.path.join(out, "noise_state.json")).read() if os.path.exists(os.path.join(out, "noise_state.json")) else None))
    logs = [l[9:] for l in buf.getvalue().splitlines()]
    return ev, logs, mod


def closes(ev): return [f"{x[1]} '{x[2]}'" for x in ev if x[0] == "close()" and x[3] == "pos"]
def opens(ev): return [f"{x[1]} {'+' if x[2] > 0 else '-'}" for x in ev if x[0] == "open()"]


OUTL = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); OUTL.append(s)


def main():
    cand = [("proposal", PROP)] + ([("amended", AMEND)] if os.path.exists(AMEND) else [])
    NORMAL, HALF = "2025-07-08", "2025-07-03"
    assert CAL.session_close(pd.Timestamp(HALF)).tz_convert(TZ).hour == 13 and CAL.session_close(pd.Timestamp(NORMAL)).tz_convert(TZ).hour == 16
    fails = []
    for cname, cpath in cand:
        P(f"\n================ candidate: {cname} ({os.path.relpath(cpath, ROOT)}) ================")
        # ---- 0. how the env value is parsed
        P("\n[0] env parsing (value -> EARLY demo / EARLY live)")
        for v in (None, "", "0", "5", "10", " 5 ", "05", "5.0", "7", "15", "-5", "abc", "5m", "1e1", "True", "None", "\u0665"):
            try:
                with contextlib.redirect_stdout(io.StringIO()): md, _ = load(cpath, False, v); ml, _ = load(cpath, True, v)
                P(f"   {v!r:8} -> demo {md.EARLY}   live {ml.EARLY}")
                if ml.EARLY != 0: fails.append(f"{cname}: LIVE EARLY != 0 for {v!r}")
                if md.EARLY not in (0, 5, 10): fails.append(f"{cname}: EARLY out of range for {v!r}")
            except BaseException as ex:
                P(f"   {v!r:8} -> CRASH {type(ex).__name__}: {ex}"); fails.append(f"{cname}: import crash for env {v!r}")
        # ---- 1. identity cases: original vs candidate must produce the same events AND the same log lines
        P("\n[1] identity vs the original (whole-day event list, IG calls, trades file, state file and log lines compared)")
        P(f"   {'case':22} {'day':10} {'scenario':26} {'orig closes':40} {'candidate closes':40} same")
        scen = [(sh, dry, fp, sk, fa, ej) for sh in ("up", "down", "flat", "late", "whip") for dry in (True, False) for fp, sk, fa, ej in ((False, None, None, None),)]
        scen += [("flat", True, True, None, None, None), ("flat", False, True, None, None, None), ("up", False, False, {"15:55", "12:55"}, None, None),
                 ("up", False, False, None, "16:00", None), ("up", False, False, None, "13:00", None), ("up", True, False, None, None, "15:50"), ("up", True, False, None, None, "15:55"), ("up", False, False, None, None, "16:00")]
        cases = [("(a) unset, demo", False, None), ("(b) flag=5, LIVE", True, "5"), ("(b) flag=10, LIVE", True, "10"), ("(b) unset, LIVE", True, None),
                 ("(d) 'abc', demo", False, "abc"), ("(d) '7', demo", False, "7"), ("(d) '', demo", False, ""), ("(d) '0', demo", False, "0"), ("(d) '5.0', demo", False, "5.0"), ("(d) '-5', demo", False, "-5")]
        nsame = ntot = 0
        for lab, live, flag in cases:
            for day in (NORMAL, HALF):
                for sh, dry, fp, sk, fa, ej in scen:
                    a, la, _ = run(ORIG, live, None if live is False and flag is None else flag, day, sh, dry, sk, fa, fp, ej)
                    b, lb, _ = run(cpath, live, flag, day, sh, dry, sk, fa, fp, ej)
                    same = (a == b) and (la == lb); ntot += 1; nsame += same
                    sc = f"{sh}{'/dry' if dry else '/ig'}{'/held' if fp else ''}{'/skip' if sk else ''}{'/fail@' + fa if fa else ''}{'/eoj@' + ej if ej else ''}"
                    if not same: fails.append(f"{cname}: identity broken {lab} {day} {sc}")
                    if (sh in ("up", "flat") and not dry and not sk and not fa and not ej) or not same:
                        P(f"   {lab:22} {day:10} {sc:26} {'; '.join(closes(a)) or '-':40} {'; '.join(closes(b)) or '-':40} {'SAME' if same else 'DIFFERENT'}")
        P(f"   identity runs: {nsame} of {ntot} identical (only a sample of rows printed above; any DIFFERENT row is always printed)")
        # ---- 2. flag=5 (and 10) on demo
        P("\n[2] flag on, DEMO: original vs candidate")
        P(f"   {'flag':5} {'day':10} {'scenario':26} {'orig: opens | closes':58} {'candidate: opens | closes':86} verdict")
        for flag in ("5", "10"):
            E = int(flag)
            for day, cm in ((NORMAL, 960), (HALF, 780)):
                em = cm - E; el = f"{em//60:02d}:{em%60:02d}"; cl = f"{cm//60:02d}:{cm%60:02d}"
                for sh, dry, fp, sk, fa, ej in scen + [("up", False, False, {el}, None, None), ("up", False, False, None, el, None), ("up", True, False, {el}, None, None), ("flat", False, True, {el}, None, None)]:
                    a, la, _ = run(ORIG, False, None, day, sh, dry, sk, fa, fp, ej); b, lb, _ = run(cpath, False, flag, day, sh, dry, sk, fa, fp, ej)
                    ca, cb = closes(a), closes(b); oa, ob = opens(a), opens(b)
                    sc = f"{sh}{'/dry' if dry else '/ig'}{'/held' if fp else ''}{'/skip ' + ','.join(sorted(sk)) if sk else ''}{'/fail@' + fa if fa else ''}{'/eoj@' + ej if ej else ''}"
                    # expectation: everything before the early minute identical; the end-of-day close moves from cm to cm-E exactly once
                    def before(ev, lim): return [x for x in ev if x[0] in ("close()", "open()", "ig.open", "ig.close") and x[1] < lim]
                    ok = before(a, el) == before(b, el) and oa == ob
                    finala = [x for x in a if x[0] == "final pos"][0][1]; finalb = [x for x in b if x[0] == "final pos"][0][1]
                    held = finala != "null" or any(x[0] == "close()" and x[3] == "pos" and x[1] >= el for x in a)   # original still holds at the early minute
                    delivered = not (sk and el in sk) and not (ej and ej <= el)                                   # the early bar reaches on_bar5
                    late_b = [c for c in cb if c[:5] >= el]
                    if not held or not delivered:
                        exp = "same as original" if not (sk and el in sk and held) else f"early bar missed -> normal close at {cl}"; ok = ok and a == b and la == lb
                    elif fa == el:
                        exp = f"early close fails -> normal close at {cl}"
                        ok = ok and len(late_b) == 2 and "early close" in late_b[0] and late_b[1] == f"{cl} 'cash close'" and finalb == "null" and len([x for x in b if x[0] == "ig.close" and x[1] >= el]) == 1
                    else:
                        exp = f"one close at {el}, nothing after"
                        ok = ok and len(late_b) == 1 and late_b[0].startswith(el) and "early close" in late_b[0] and finalb == "null"
                        ok = ok and [x for x in b if x[0] in ("open()", "ig.open") and x[1] >= el] == []
                        ok = ok and [x for x in b if x[0] == "close()" and x[1] > el and x[3] == "pos"] == []
                        if not dry: ok = ok and [x[1] for x in b if x[0] == "ig.close" and x[1] >= el] == [el]
                    if not ok: fails.append(f"{cname}: flag={flag} demo {day} {sc}: expected {exp}")
                    P(f"   {flag:5} {day:10} {sc:26} {(','.join(oa) or '-') + ' | ' + ('; '.join(ca) or '-'):58} {(','.join(ob) or '-') + ' | ' + ('; '.join(cb) or '-'):86} {'OK' if ok else 'FAIL'} ({exp})")
        # ---- 3. stale_check at start-up unchanged (position from an earlier day in the state file)
        P("\n[3] stale_check at start-up and end_of_job, flag=5 demo vs original")
        for path, flag in ((ORIG, None), (cpath, "5")):
            res = []
            for nowny, posday in (("2025-07-08 15:56", "2025-07-08"), ("2025-07-08 16:00", "2025-07-08"), ("2025-07-08 09:00", "2025-07-07"), ("2025-07-03 12:56", "2025-07-03"), ("2025-07-03 13:05", "2025-07-03")):
                CLOCK[0] = pd.Timestamp(nowny, tz=TZ).tz_convert("UTC").to_pydatetime(); buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    mod, out = load(path, False, flag)
                    json.dump(dict(pos=dict(deal_id="dry", side=1, px=20000.0, sz=0.2, day=posday, t="x")), open(os.path.join(out, "noise_state.json"), "w"))
                    e = mod.NoiseEngine(None, "GBP", True, None, Eng(make_bars("2025-07-08", "flat")), None, None, "NQ"); after_init = e.st["pos"] is None
                    e.end_of_job(); after_eoj = e.st["pos"] is None
                res.append((nowny, posday, "closed at start" if after_init else "kept at start", "closed at job end" if after_eoj and not after_init else "-" if after_init else "kept at job end"))
            P(f"   {'original' if path == ORIG else cname + ' flag=5':18}", res)
            if path == ORIG: base = res
            elif res != base: fails.append(f"{cname}: stale_check/end_of_job differ")
        P(f"\n   {cname}: {'NO FAILURES' if not [f for f in fails if f.startswith(cname)] else 'FAILURES: ' + ' || '.join(f for f in fails if f.startswith(cname))}")
    open(os.path.join(os.path.dirname(__file__), "harness_out.txt"), "w").write("\n".join(OUTL) + "\n")
    return fails


if __name__ == "__main__":
    f = main(); sys.exit(1 if f else 0)
