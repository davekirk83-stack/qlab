"""Checker 546: builds ig_coil_engine_amended.py from proposal/ig_coil_engine_patched.py by exact text replacement (each must match once)."""
import sys, os
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); s = open(H + "/proposal/ig_coil_engine_patched.py").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)

# 1. only the exact value "hold10" switches the mode on (a mistyped value used to leave a stored wait blocking every later signal)
rep('ENTRY = "" if LIVE else os.environ.get("IG_COIL_ENTRY", ""); TRACK = (not LIVE) and os.environ.get("IG_COIL_TRACK", "") == "1"',
    '_en = "" if LIVE else os.environ.get("IG_COIL_ENTRY", "").strip().lower()\n'
    'ENTRY = "hold10" if _en == "hold10" else ""; TRACK = (not LIVE) and os.environ.get("IG_COIL_TRACK", "") == "1"   # checker 546: only the exact value hold10 switches it on')
rep('''        if ENTRY or TRACK: log(f"demo entry mode: {ENTRY or 'market'}{' + every-signal log' if TRACK else ''} (doc 547)")\n''',
    '''        if ENTRY or TRACK: log(f"demo entry mode: {ENTRY or 'market'}{' + every-signal log' if TRACK else ''} (doc 547)")\n'''
    '''        if _en and not ENTRY: log(f"IG_COIL_ENTRY={_en!r} is not a known entry mode - ignored, entries at market")\n'''
    '''        self.hold_bar = None   # checker 546: the bar a hold10 decision was made on (the backtest keeps the slot through that bar)\n''')
# 2. the decision is given the bar's tick count (stalled-stream test)
rep("            try: self.hold_step(ts, nxt, b)\n", "            try: self.hold_step(ts, nxt, b, ticks)\n")
# 3. a setup on the decision bar itself is not a new signal (backtest: busy until the entry minute)
rep('        elif ENTRY and self.st.get("wait"): why = "skipped: waiting on an earlier signal (hold10)"',
    '        elif ENTRY and (self.st.get("wait") or self.hold_bar == ts): why = "skipped: waiting on an earlier signal (hold10)"   # checker 546: also the decision bar itself, as in the backtest')
# 4. the stored reading keeps side as a whole number (it was stored as 1.0 and reached the order and the trades file as 1.0)
rep('''r={k: (float(v) if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool) else bool(v) if isinstance(v, (bool, np.bool_)) else v) for k, v in r.items()})''',
    '''r={k: (bool(v) if isinstance(v, (bool, np.bool_)) else int(v) if isinstance(v, (int, np.integer)) else float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})''')
# 5. hold_step rewritten
a = s.index("    def hold_step(self, ts, nxt, b):"); b = s.index("    def live_lost(self):")
new = '''    def hold_step(self, ts, nxt, b, ticks=np.nan):
        w = self.st.get("wait")
        if w and ENTRY == "hold10":
            bar = pd.Timestamp(w["bar"]); due = bar + pd.Timedelta(minutes=5 * HOLD_BARS)
            if ts >= due:
                self.st["wait"] = None; self.save()                                 # checker 546: cleared and saved FIRST - whatever happens below, one decision per signal
                if ts == due: self.hold_bar = ts
                side = int(w["side"]); sc = float(w["close"]); n = 0; last = adv = run = np.nan
                try:
                    n, last, adv = self.path_after(b, bar, side, sc, HOLD_BARS); day = trading_day(nxt)
                    if n: adv = round(adv, 2); run = round(side * (last - sc), 2)   # to the penny: a touch at exactly 30.0 cancels, a run of exactly 25.0 is allowed (as the backtest)
                    if ts > due or n < HOLD_BARS or not len(b) or b.index[-1] != ts: out = "no trade: bars missing during the wait"
                    elif ticks < 20 or (len(self.vols) >= 2 and self.vols[-2] < 20): out = "no trade: stalled-stream bar during the wait"   # same guard as a signal bar: a near-empty bar has no real low/high/close
                    elif adv >= HOLD_ADV: out = f"no trade: went {adv:.1f} against during the wait"
                    elif run > HOLD_RUN: out = f"no trade: already {run:.1f} beyond the signal"
                    elif self.st.get("pos") or self.st.get("pending"): out = "no trade: position or unsettled exit"
                    elif closed_for_entry(ts): out = "no trade: closed window"
                    elif SKIPH and SKIPH[0] <= pd.Timestamp(nxt).hour < SKIPH[1]: out = "no trade: European morning (demo test, doc 420)"   # the stand-aside hours are about when the order goes
                    elif self.st["days"].get(day, 0) >= MAXD: out = "no trade: 5 trades today"
                    elif self.beq and not self.beq.day_ok(): out = "no trade: book day stop"
                    else: out = self.open(dict(w["r"], side=side), ts, day, float(last))
                except Exception:
                    log("hold decision error:", traceback.format_exc())
                    out = "error at the decision: a position IS on the book (see the job log)" if self.st.get("pos") else "error at the decision: no position recorded (see the job log)"
                log(f"hold10 {w['bar']} {'BUY' if side == 1 else 'SELL'} signal {sc:.1f}: worst against {adv:.1f}, now {run:+.1f} -> {out}")
                self.hold_log(w["bar"], side, sc, "decision", n, last, adv, out, c10=last, a10=adv, n10=n)
        if TRACK and self.st.get("track"):
            keep = []
            for q in self.st["track"]:
                bar = pd.Timestamp(q["bar"])
                if ts < bar + pd.Timedelta(minutes=20): keep.append(q); continue
                try:
                    n2, c10, a10 = self.path_after(b, bar, q["side"], q["close"], 2); n4, c20, a20 = self.path_after(b, bar, q["side"], q["close"], 4)
                    self.hold_log(q["bar"], q["side"], q["close"], "track", n4, c20, a20, q["what"], c10=c10, a10=a10, n10=n2)
                except Exception: log("hold track error (entry dropped):", traceback.format_exc())
            if len(keep) != len(self.st["track"]): self.st["track"] = keep; self.save()

    def hold_log(self, bar, side, close, kind, n, last, adv, what, c10=np.nan, a10=np.nan, n10=0):
        """One row per hold10 decision (kind decision: the two wait bars, in both the _10 and the last columns) and, with TRACK, one per setup 20 minutes on (kind track:
        _10 = the first two bars after the signal bar, last = the first four). The decision bar is always bar + 10 minutes; coil_trades.csv carries it as signal_bar."""
        new = not os.path.exists(HOLDLOG) or os.path.getsize(HOLDLOG) == 0
        with open(HOLDLOG, "a") as f:
            if new: f.write("bar,side,signal_close,kind,bars_10,close_10,worst_against_10,bars_seen,close_last,worst_against,what,logged\\n")
            f.write(f"{bar},{int(side)},{float(close):.1f},{kind},{n10},{c10:.1f},{a10:.1f},{n},{last:.1f},{adv:.1f},{' '.join(str(what).replace(',', ';').split())},{utcnow().isoformat(timespec='seconds')}\\n")

'''
s = s[:a] + new + s[b:]
open(H + "/ig_coil_engine_amended.py", "w").write(s)
