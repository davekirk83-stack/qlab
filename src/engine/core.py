"""Doc 287 - ONE engine for test, demo and live replay.

Bar-by-bar, event driven. A strategy is a small class with on_session_start / on_bar that places orders through the context.
The engine owns everything that has caused bugs in one-off scripts: sessions from the real exchange calendar, fills, spread,
commission, funding, minimum stake, sizing, gaps, same-bar stop/target ambiguity, end-of-day flattening, and the statistics.

Fill rules (stated once, used everywhere):
  market order      -> fills at the NEXT bar's open (+/- half spread). Never at the bar that generated it.
  stop entry        -> fills when the bar trades through the level; at the level, or at the open if the bar gaps past it.
  limit entry       -> fills only if the bar trades strictly through the level (touch is not a fill); at the level, or open if gapped.
  protective stop   -> same as stop entry, in the closing direction; gaps fill at the open (worse).
  target            -> same as limit; gaps fill at the open (better is allowed only if the open is past the target).
  stop AND target inside one bar -> the STOP is assumed first (conservative), unless the bar opened beyond the target.
  flatten_at        -> market exit at the first bar at/after that time (EOD = the session close bar's close).
Costs: spread (points or bp of price, round trip split across entry and exit), commission per unit, funding per night held
(weekend = 3 nights), min stake / stake step. Everything is reported per trade in R and in account currency."""
from __future__ import annotations
import math, numpy as np, pandas as pd
from dataclasses import dataclass, field
import exchange_calendars as xc

@dataclass
class Instrument:
    name: str
    calendar: str = "XNYS"             # exchange calendar used for sessions
    spread_pts: float = 0.0            # round-trip spread in price points (IG quote) ...
    spread_bp: float = 0.0             # ... or in bp of price (used if spread_pts == 0)
    commission_per_unit: float = 0.0   # e.g. $0.0005/share
    funding_bp_night: float = 0.0      # charged on notional per night held
    point_value: float = 1.0           # currency per point per 1 unit (IG £/pt stake: 1 unit = £1/pt)
    min_size: float = 0.0              # minimum stake
    size_step: float = 0.0             # stake increment (0 = continuous)
    def half_spread(self, px):
        return (self.spread_pts if self.spread_pts else px * self.spread_bp / 1e4) / 2

@dataclass
class Order:
    side: int                 # +1 buy/long, -1 sell/short
    kind: str                 # "market" | "stop" | "limit"
    level: float = math.nan
    stop: float = math.nan    # protective stop price for the resulting position
    target: float = math.nan  # profit target price
    risk_frac: float = 0.01   # fraction of equity lost if the stop is hit (sizing)
    size: float = math.nan    # explicit size overrides risk sizing
    target_R: float = math.nan   # if set, target = fill +/- target_R x |fill - stop| (set from the actual fill)
    tag: str = ""
    expires: pd.Timestamp | None = None

@dataclass
class Position:
    side: int; size: float; entry: float; entry_t: pd.Timestamp; stop: float; target: float; risk_pts: float; tag: str
    cost: float = 0.0; mfe: float = 0.0; mae: float = 0.0; nights: int = 0

class Context:
    """what a strategy sees: current bar index, history up to now, session info, and order methods"""
    def __init__(self, eng): self.e = eng
    @property
    def i(self): return self.e.i
    @property
    def t(self): return self.e.T[self.e.i]
    def bar(self, k=0):  # k=0 current bar, k=-1 previous
        j = self.e.i + k; return self.e.O[j], self.e.H[j], self.e.L[j], self.e.C[j]
    @property
    def session_bar(self): return self.e.sbar[self.e.i]          # 0 = first bar of the session
    @property
    def session_open_i(self): return self.e.i - self.e.sbar[self.e.i]
    @property
    def last_bar_of_session(self): return self.e.last[self.e.i]
    @property
    def position(self): return self.e.pos
    @property
    def equity(self): return self.e.equity
    def place(self, o: Order): self.e.pending.append(o)
    def cancel_all(self): self.e.pending = []
    def flatten(self, why="strategy"): self.e.exit_next_open = why
    def move_stop(self, px):
        if self.e.pos is not None: self.e.pos.stop = px
    def move_target(self, px):
        if self.e.pos is not None: self.e.pos.target = px

class Engine:
    def __init__(self, bars: pd.DataFrame, inst: Instrument, strategy, equity0=25000.0, max_leverage=4.0, compound=True,
                 session_only=True, flatten_eod=True, bar_minutes=None):
        b = bars.copy(); b.index = pd.DatetimeIndex(b.index); b.index = b.index.tz_localize("UTC") if b.index.tz is None else b.index.tz_convert("UTC")
        b = b[~b.index.duplicated(keep="last")].sort_index()
        self.inst, self.s, self.eq0, self.lev, self.compound, self.flat_eod = inst, strategy, equity0, max_leverage, compound, flatten_eod
        bm = bar_minutes or int(round(pd.Series(b.index).diff().dt.total_seconds().median() / 60))
        self.bm = bm
        # sessions from the real calendar: tag each bar with its session; drop bars outside sessions if session_only
        if inst.calendar not in ("24/5", "24/7"):
            cal = xc.get_calendar(inst.calendar); sch = cal.schedule.loc[str(b.index[0].date()):str(b.index[-1].date())]
            so, sc = sch.open.values.astype("datetime64[ns]"), sch.close.values.astype("datetime64[ns]")
            ts = b.index.values.astype("datetime64[ns]").astype("datetime64[ns]")
            k = np.searchsorted(so, ts, side="right") - 1
            ok = (k >= 0) & (ts < sc[np.clip(k, 0, len(sc) - 1)]) & (ts >= so[np.clip(k, 0, len(so) - 1)])
            b["_sess"] = np.where(ok, k, -1)
            if session_only: b = b[b._sess >= 0]
            self.sess_close = pd.DatetimeIndex(sc).tz_localize("UTC") if pd.DatetimeIndex(sc).tz is None else pd.DatetimeIndex(sc)
            self.sess_label = sch.index
        else:
            d = b.index.normalize(); b["_sess"] = pd.factorize(d)[0]
        self.b = b; self.T = b.index; self.O, self.H, self.L, self.C = (b[c].values.astype(float) for c in ("open", "high", "low", "close"))
        s = b._sess.values; first = np.r_[True, s[1:] != s[:-1]]; self.last = np.r_[s[1:] != s[:-1], True]
        self.sbar = np.zeros(len(b), int); c = 0
        for j in range(len(b)): c = 0 if first[j] else c + 1; self.sbar[j] = c
        self.sess = s

    # ---- sizing and costs
    def _size(self, o: Order, entry, stop):
        if not math.isnan(o.size): sz = o.size
        else:
            risk_pts = abs(entry - stop)
            if risk_pts <= 0: return 0.0
            eq = self.equity if self.compound else self.eq0
            sz = eq * o.risk_frac / (risk_pts * self.inst.point_value)
            sz = min(sz, eq * self.lev / (entry * self.inst.point_value))
        if self.inst.size_step: sz = math.floor(sz / self.inst.size_step) * self.inst.size_step
        return sz if sz >= self.inst.min_size and sz > 0 else 0.0

    def _open(self, o: Order, px_raw, j):
        hs = self.inst.half_spread(px_raw); px = px_raw + o.side * hs
        stop = o.stop; tgt = o.target
        if not math.isnan(o.target_R) and not math.isnan(stop): tgt = px + o.side * o.target_R * abs(px - stop)
        sz = self._size(o, px, stop if not math.isnan(stop) else px * (1 - o.side * 0.01))
        if sz <= 0: return
        com = self.inst.commission_per_unit * sz
        self.pos = Position(o.side, sz, px, self.T[j], stop, tgt, abs(px - stop) if not math.isnan(stop) else math.nan, o.tag, cost=com + hs * sz * self.inst.point_value)
        self.equity -= com

    def _close(self, px_raw, j, why):
        p = self.pos; hs = self.inst.half_spread(px_raw); px = px_raw - p.side * hs
        com_in = self.inst.commission_per_unit * p.size; com_out = com_in
        fund = self.inst.funding_bp_night / 1e4 * p.entry * p.size * self.inst.point_value * p.nights
        gross = p.side * (px - p.entry) * p.size * self.inst.point_value          # spread already inside entry/exit prices
        pnl = gross - com_in - com_out - fund
        self.equity += gross - com_out - fund                                     # entry commission was taken at the open
        risk = p.risk_pts * p.size * self.inst.point_value if p.risk_pts == p.risk_pts and p.risk_pts > 0 else math.nan
        spread_ccy = (self.inst.half_spread(p.entry) + hs) * p.size * self.inst.point_value
        self.trades.append(dict(tag=p.tag, side=p.side, entry_t=p.entry_t, exit_t=self.T[j], entry=p.entry, exit=px, size=p.size, risk=risk,
                                pnl=pnl, R=pnl / risk if risk == risk else math.nan, cost=spread_ccy + com_in + com_out + fund, nights=p.nights, why=why,
                                mfe_R=p.mfe / p.risk_pts if p.risk_pts == p.risk_pts and p.risk_pts > 0 else math.nan, equity=self.equity))
        self.pos = None

    # ---- main loop
    def run(self):
        self.equity = self.eq0; self.pos = None; self.pending = []; self.trades = []; self.exit_next_open = None
        ctx = Context(self); eqc = np.empty(len(self.T))
        has_start = hasattr(self.s, "on_session_start")
        for j in range(len(self.T)):
            self.i = j; o_, h_, l_, c_ = self.O[j], self.H[j], self.L[j], self.C[j]
            if self.sbar[j] == 0:
                if self.pos is not None and j > 0: self.pos.nights += max(1, (self.T[j].normalize() - self.T[j - 1].normalize()).days)
                if has_start: self.s.on_session_start(ctx)
            # 1) strategy-requested exit at this bar's open
            if self.exit_next_open and self.pos is not None: self._close(o_, j, self.exit_next_open)
            self.exit_next_open = None
            # 2) pending entries (orders placed on earlier bars)
            if self.pos is None and self.pending:
                keep = []
                for od in self.pending:
                    if od.expires is not None and self.T[j] >= od.expires: continue
                    fill = None
                    if od.kind == "market": fill = o_
                    elif od.kind == "stop":
                        if od.side > 0 and h_ >= od.level: fill = max(o_, od.level)
                        if od.side < 0 and l_ <= od.level: fill = min(o_, od.level)
                    elif od.kind == "limit":
                        if od.side > 0 and l_ < od.level: fill = min(o_, od.level)
                        if od.side < 0 and h_ > od.level: fill = max(o_, od.level)
                    if fill is not None and self.pos is None:
                        self._open(od, fill, j); self.entry_kind = od.kind
                        if self.pos is not None and od.kind != "market":
                            # entered intrabar: the rest of this bar can still hit the stop (conservative) but not the target
                            p = self.pos
                            if not math.isnan(p.stop) and ((p.side > 0 and l_ <= p.stop) or (p.side < 0 and h_ >= p.stop)):
                                self._close(p.stop, j, "stop (entry bar)")
                        continue
                    keep.append(od)
                self.pending = keep if self.pos is None else []
            # 3) manage the open position on this bar
            p = self.pos
            if p is not None and (p.entry_t != self.T[j] or getattr(self, 'entry_kind', '') == 'market'):   # a market fill is at the open, so the whole bar counts
                hit_s = not math.isnan(p.stop) and ((p.side > 0 and l_ <= p.stop) or (p.side < 0 and h_ >= p.stop))
                hit_t = not math.isnan(p.target) and ((p.side > 0 and h_ >= p.target) or (p.side < 0 and l_ <= p.target))
                gap_t = hit_t and ((p.side > 0 and o_ >= p.target) or (p.side < 0 and o_ <= p.target))
                if gap_t: self._close(o_, j, "target (gap)")
                elif hit_s: self._close(min(o_, p.stop) if p.side > 0 else max(o_, p.stop), j, "stop")
                elif hit_t: self._close(p.target, j, "target")
            if self.pos is not None:
                p = self.pos; fav = (h_ - p.entry) if p.side > 0 else (p.entry - l_); adv = (p.entry - l_) if p.side > 0 else (h_ - p.entry)
                p.mfe = max(p.mfe, fav); p.mae = max(p.mae, adv)
            # 4) strategy sees the completed bar
            self.s.on_bar(ctx)
            # 5) end of session
            if self.last[j]:
                if self.flat_eod and self.pos is not None: self._close(c_, j, "end of day")
                if self.flat_eod: self.pending = [od for od in self.pending if getattr(od, "gtc", False)]   # daily-bar mode (flatten_eod=False) keeps orders for the next bar
            m2m = 0.0
            if self.pos is not None: m2m = self.pos.side * (c_ - self.pos.entry) * self.pos.size * self.inst.point_value
            eqc[j] = self.equity + m2m
        self.curve = pd.Series(eqc, index=self.T)
        return self.report()

    def report(self):
        T = pd.DataFrame(self.trades)
        if T.empty: return dict(trades=T, stats=dict(n=0), curve=self.curve)
        return dict(trades=T, stats=stats(T, self.curve, self.eq0), curve=self.curve)

def stats(T: pd.DataFrame, curve: pd.Series | None, eq0: float):
    r = T.R.dropna(); n = len(T)
    mon = T.groupby(pd.DatetimeIndex(T.exit_t).tz_localize(None).to_period("M")).R.sum()
    t_mon = mon.mean() / mon.std() * math.sqrt(len(mon)) if len(mon) > 2 and mon.std() > 0 else math.nan
    yrs = T.groupby(pd.DatetimeIndex(T.exit_t).year).pnl.sum()
    out = dict(n=n, avg_R=round(r.mean(), 4), t_trade=round(r.mean() / r.std() * math.sqrt(len(r)), 2) if len(r) > 2 else math.nan, t_month=round(t_mon, 2),
               hit=round((T.pnl > 0).mean(), 3), avg_cost_R=round((T.cost / T.risk).median(), 3),
               pnl=round(T.pnl.sum(), 2), years_pos=f"{(yrs > 0).sum()}/{len(yrs)}")
    h = n // 2; out["R_h1"], out["R_h2"] = round(r.iloc[:h].mean(), 4), round(r.iloc[h:].mean(), 4)
    if curve is not None and len(curve):
        d = curve.resample("1D").last().dropna(); yrs_n = (d.index[-1] - d.index[0]).days / 365.25
        out["cagr"] = round((d.iloc[-1] / eq0) ** (1 / yrs_n) - 1, 4) if yrs_n > 0 and d.iloc[-1] > 0 else math.nan
        out["max_dd"] = round(float((d / d.cummax() - 1).min()), 4)
        dr = d.pct_change().dropna(); out["sharpe"] = round(dr.mean() / dr.std() * math.sqrt(252), 2) if dr.std() > 0 else math.nan
        out["per_day_ccy"] = round(T.pnl.sum() / max(len(d), 1), 2); out["trades_per_day"] = round(n / max(len(d), 1), 2)
    return out
