"""Doc 306 s.2 - crypto trend book (copy of Zarattini, Pagani & Barbon 2025 'Catching Crypto Trends'), BTC and ETH, Revolut X spot.
DK 3 Dec 08:57: "Keep the crypto book. BTC has been in the doldrums but is soon going to bounce back in a historic way."
Rules exactly as src/research/crypto_trend_zarattini.py: 9 Donchian channels (5..360 days) on daily high/low; per channel long on an n-day
high, out when the close falls below a trailing midpoint stop; weight = share of channels long x min(1, 25% / 90-day realised vol).
Once per UTC day (first run after 00:15 UTC) it computes the target weight from completed daily candles and rebalances to it.
PAPER until DK turns it live (REVX_TREND_LIVE_ENABLED is DK's switch; Claude never sets it). Book size: GBP 100 per coin (paper).
State and ledger: runs/revx_trend_dry/."""
import os, sys, json, datetime as dt
import numpy as np, pandas as pd

if os.environ.get("REVX_TREND_LIVE_ENABLED"): sys.exit("revx_trend: live order path not built yet - paper only")
ROOT = os.environ.get("QLAB_ROOT", os.getcwd()); OUT = f"{ROOT}/runs/revx_trend_dry"; os.makedirs(OUT, exist_ok=True)
LB = [5, 10, 20, 30, 60, 90, 150, 250, 360]; TV = 0.25; COST = 0.0015; BOOK_GBP = 100.0
COINS = {"BTC": "BTC-USD", "ETH": "ETH-USD"}
STATE = f"{OUT}/state.json"; LEDGER = f"{OUT}/ledger.csv"


def target_weight(d):
    c, h, l = d.close, d.high, d.low; sig = []
    for n in LB:
        up = h.rolling(n).max().shift(1); dn = l.rolling(n).min().shift(1); mid = (up + dn) / 2
        on, stop = False, np.nan
        for i in range(len(d)):
            if np.isnan(up.iloc[i]): continue
            if not on and c.iloc[i] >= up.iloc[i]: on, stop = True, mid.iloc[i]
            elif on:
                stop = max(stop, mid.iloc[i])
                if c.iloc[i] < stop: on = False
        sig.append(float(on))
    vol = c.pct_change().rolling(90).std().iloc[-1] * np.sqrt(365)
    return float(np.mean(sig) * min(1.0, TV / vol)), float(np.mean(sig)), float(vol)


def main():
    now = dt.datetime.now(dt.timezone.utc); today = now.date().isoformat()
    st = json.load(open(STATE)) if os.path.exists(STATE) else {"day": None, "coins": {}}
    if st.get("day") == today or now.hour * 60 + now.minute < 15: print("revx_trend: already done today / before 00:15 UTC"); return
    import yfinance as yf
    rows = []
    for coin, tk in COINS.items():
        y = yf.download(tk, period="3y", interval="1d", auto_adjust=False, progress=False)
        if isinstance(y.columns, pd.MultiIndex): y.columns = y.columns.get_level_values(0)
        y = y.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna(); y.index = pd.to_datetime(y.index, utc=True)
        y = y[y.index.date < now.date()]                        # completed UTC days only
        if len(y) < 460: print(f"revx_trend {coin}: only {len(y)} days - skipped"); continue
        w, share, vol = target_weight(y); px = float(y.close.iloc[-1])
        c = st["coins"].get(coin, {"w": 0.0, "px": px, "eq": BOOK_GBP})
        eq = c["eq"] * (1 + c["w"] * (px / c["px"] - 1))          # mark the held weight to today's close
        eq -= abs(w - c["w"]) * eq * COST                         # rebalance cost
        st["coins"][coin] = {"w": round(w, 4), "px": px, "eq": round(eq, 4)}
        rows.append([today, coin, px, round(share, 3), round(vol, 3), round(c["w"], 4), round(w, 4), round(eq, 4)])
        print(f"revx_trend {coin}: close {px:,.0f}  channels long {share:.0%}  vol {vol:.0%}  weight {c['w']:.2f} -> {w:.2f}  paper book GBP {eq:.2f}")
    st["day"] = today; json.dump(st, open(STATE, "w"), indent=1)
    new = not os.path.exists(LEDGER)
    with open(LEDGER, "a") as f:
        if new: f.write("day,coin,close,share_long,vol,w_prev,w_new,book_gbp\n")
        for r in rows: f.write(",".join(map(str, r)) + "\n")


if __name__ == "__main__": main()
