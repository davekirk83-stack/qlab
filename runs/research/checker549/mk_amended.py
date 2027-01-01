src = open("/home/claude/qlab/src/ig_daily_books.py").read()
anchor = '        f = os.path.join(root, "runs", "gex", "gex_daily.csv")\n'
assert src.count(anchor) == 1
block = '''        # doc 549 (1 Jan 2027, S8; amended by checker 549): SqueezeMetrics first - it is the series the rule was tested on (doc 260, doc 537) and the recorder now refreshes it on every run.
        # Our own reading from Yahoo's option chain is on a different scale and has read negative on 9 of 13 matched days against SqueezeMetrics' 4, so it is the fallback only.
        # In its own try: a missing, empty or malformed SqueezeMetrics file, a blank or non-numeric last reading, or a reading over 5 days old all fall through to the own recorder exactly as before.
        try:
            fs = os.path.join(root, "runs", "gex", "squeezemetrics_dix.csv")
            if os.path.exists(fs):
                q = _pd.read_csv(fs, usecols=["date", "gex"]); now = _pd.Timestamp.utcnow().tz_localize(None)
                q["date"] = _pd.to_datetime(q["date"], errors="coerce"); q["gex"] = _pd.to_numeric(q["gex"], errors="coerce")
                q = q[q["date"].notna() & (q["date"] <= now)].sort_values("date", kind="stable")   # rows with no date or a date in the future are ignored; the latest date decides even if the file is out of order
                if len(q) and (now - q["date"].iloc[-1]).days <= 5 and math.isfinite(float(q["gex"].iloc[-1])):
                    _GEX = float(q["gex"].iloc[-1]) < 0; log(f"dealer gamma: SqueezeMetrics {q['date'].iloc[-1].date()} {float(q['gex'].iloc[-1]) / 1e9:+.2f}bn -> {'negative' if _GEX else 'positive'}"); return _GEX
        except Exception as e: log("gex read (SqueezeMetrics unreadable - using our own recorder):", e)
'''
out = src.replace(anchor, block + anchor)
open("ig_daily_books_amended.py", "w").write(out)
