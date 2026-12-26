import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_ignition_his_panel as HP
CE = HP.CE; TZ = "America/New_York"; FIVE = 5 * 60 * 10**9; MIN = 60 * 10**9
def load_m1():
    fs = sorted(set(glob.glob("data_dukas/USATECHIDXUSD_*1m.csv.gz")) | set(glob.glob("data_dukas/USATECHIDXUSD_1m.csv.gz")))
    m1 = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m1.index = pd.to_datetime(m1.index, utc=True)
    return m1[m1.index >= "2026-03-01"]
def load_true(f):
    t = pd.read_csv(f, index_col=0, parse_dates=True); t.index = pd.to_datetime(t.index, utc=True); t["delta"] = t.buy.astype("int64") - t.sell.astype("int64"); return t
def signals(t):
    F = CE.features(t, -1.0); K = F[F.core != 0]; mask = (K.pHTF & K.pR).values; s = np.zeros(len(F), int); s[F.index.get_indexer(K.index[mask])] = K.core[mask].values
    return F, s
class Sim:
    """My own simulator. Records the signal bar index of every trade."""
    def __init__(self, F, m1):
        self.ti = m1.index.values.astype("datetime64[ns]").astype("int64"); self.O, self.H, self.L = m1.open.values, m1.high.values, m1.low.values
        nym = m1.index.tz_convert(TZ); self.mm = (nym.hour * 60 + nym.minute).values
        ny = F.index.tz_convert(TZ); mins = (ny.hour * 60 + ny.minute).values; dow = ny.dayofweek.values
        self.closed = ((mins >= 955) & (mins < 1085)) | (dow == 5) | ((dow == 6) & (mins < 1085)) | ((dow == 4) & (mins >= 955))
        self.tday = np.array((ny + pd.Timedelta(hours=6)).date); self.bt = F.index.values.astype("datetime64[ns]").astype("int64"); self.c = F.close.values
    def path(self, k, side):
        O, H, L, ti, mm = self.O, self.H, self.L, self.ti, self.mm
        e = O[k]; stop = e - side * 50.0; best = e; j = k
        while j < len(ti):
            if 955 <= mm[j] < 1085: return j, O[j], "day end"
            lo, hi = L[j], H[j]
            if side == 1:
                if lo <= stop: return j, (min(stop, O[j]) if O[j] < stop else stop), ("stop" if stop < e else "trail")
                if hi > best:
                    best = hi
                    if best - e >= 47.0: stop = max(stop, best - 27.5)
            else:
                if hi >= stop: return j, (max(stop, O[j]) if O[j] > stop else stop), ("stop" if stop > e else "trail")
                if lo < best:
                    best = lo
                    if e - best >= 47.0: stop = min(stop, best + 27.5)
            j += 1
        return None
    def run(self, sig, take=None, mode="control", delay=0, runskip=None):
        """take: bool array per bar (gate pass). mode: control | free (skipped frees slot) | phantom (skipped tracked on paper).
        delay: bars late (0 or 1). runskip: if set and delay, skip (free) when price ran > runskip pts beyond signal close by the decision bar close."""
        ti, bt = self.ti, self.bt; T = []; busy = -1; last_exit = -10**9; count = {}
        for i in np.where(sig != 0)[0]:
            if bt[i] + FIVE <= busy or self.closed[i] or i - last_exit < 5 or count.get(self.tday[i], 0) >= 5: continue
            real = True if (take is None or mode == "control") else bool(take[i])
            if mode == "free" and not real: continue
            side = int(sig[i]); te = bt[i] + FIVE * (1 + delay)
            if delay:
                jb = i + delay
                if jb >= len(bt) or bt[jb] - bt[i] != FIVE * delay or self.closed[jb]: continue
                if runskip is not None and real and (self.c[jb] - self.c[i]) * side > runskip: continue
            k = np.searchsorted(ti, te)
            if k >= len(ti) or ti[k] - te > 10 * MIN: continue
            r = self.path(k, side)
            if r is None: break
            j, x, how = r; e = self.O[k]; m = self.mm[k]
            T.append(dict(i=i, sb=pd.Timestamp(bt[i], tz="UTC"), t=pd.Timestamp(ti[k], tz="UTC"), side=side, entry=e, exit=x, pts=(x - e) * side, how=how, cash=570 <= m < 960, real=real, lag=(ti[k] - te) / MIN, mins=(ti[j] - ti[k]) / MIN))
            busy = ti[j]; last_exit = int(np.searchsorted(bt, ti[j])); count[self.tday[i]] = count.get(self.tday[i], 0) + 1
        T = pd.DataFrame(T); T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2); return T
def surge(vol, n=20):
    return vol / vol.rolling(n).mean().shift(1)
