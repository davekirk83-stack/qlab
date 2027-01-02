# IG vs paper — daily log

Daily check (doc 189). Tally: both feeds / paper only while runner live / IG only; slippage = IG fill vs IG signal close, negative = against us.

## 2026-11-05 (NY day) — checked 2026-11-06

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-05 New York
  09:30 NY SELL IG only    paper close       nan  IG close   27856.0  taken
  10:50 NY SELL both       paper close   26764.8  IG close   26762.3  taken
  15:05 NY SELL paper only paper close   26781.4  IG close       nan  IG runner was live, its feed gave no signal
  agreement: 1/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 09:30 NY side -1: filled 27858.8 vs IG signal close 27856.0 -> -2.8 pts against us; result +110.7 pts (ig_limit)
  IG fill 10:50 NY side -1: filled 26767.7 vs IG signal close 26762.3 -> -5.4 pts against us; result -85.0 pts (ig_stop)
  paper trade 10:50 NY side -1: +0.5 pts (be)
  paper trade 15:05 NY side -1: +0.5 pts (be)

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-05 New York
  10:50 NY SELL paper only paper close   26764.8  IG close       nan  IG runner not running then (coverage, not a feed difference)
  15:05 NY SELL paper only paper close   26781.4  IG close       nan  IG runner was live, its feed gave no signal
  agreement: 0/1 signals on both feeds while the IG runner was live (1 paper signals fell outside its sessions)
  paper trade 10:50 NY side -1: +0.5 pts (be)
  paper trade 15:05 NY side -1: +0.5 pts (be)
```

Day: ig_demo both 1 / paper-only-while-live 1 / IG-only 1, slippage mean -4.1 pts (2 fills: -2.8, -5.4). ig_live both 0 / paper-only-while-live 1 / IG-only 0, no fills (1 paper signal outside session).

Running tally (from 2026-11-05): ig_demo agree 1/3, mean slippage -4.1 pts over 2 fills; ig_live agree 0/1, no fills.

Flag: ig_live missed the 15:05 NY SELL that paper took (runner live, its feed gave no signal).

## 2026-11-06 (NY day) — checked 2026-11-07

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-06 New York
  no Ignition signal on either feed — agree

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-06 New York
  no Ignition signal on either feed — agree
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 0, no fills. ig_live both 0 / paper-only-while-live 0 / IG-only 0, no fills.

Running tally (from 2026-11-05): ig_demo agree 1/3, mean slippage -4.1 pts over 2 fills; ig_live agree 0/1, no fills.

## 2026-11-09 (NY day) — checked 2026-11-10

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-09 New York
  no Ignition signal on either feed — agree

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-09 New York
  09:40 NY BUY  IG only    paper close       nan  IG close   27568.6  taken
  17:35 NY BUY  IG only    paper close       nan  IG close   27937.4  cooloff
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 09:40 NY side +1: filled 27568.0 vs IG signal close 27568.6 -> -0.6 pts against us; result +32.7 pts (ig_limit)
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 0, no fills (note: no ig_demo bars files for 2026-11-09 — the demo NQ runner does not appear to have run that day, so "agree" here is empty coverage). ig_live both 0 / paper-only-while-live 0 / IG-only 2 (1 taken, 1 cooloff), slippage -0.6 pts over 1 fill (negative = filled better than the signal close).

Caveat: the paper feed (data_nq_cache/nq_5m.csv) has gaps on 2026-11-09 UTC — no bars 09:00–09:55, 14:00–15:55 and 21:15–22:55 UTC. The 14:00–15:55 UTC hole is 09:00–10:55 NY, which covers the live 09:40 NY BUY, so the "IG only" taken trade is a paper data gap, not a feed disagreement. ig_vs_paper.py marks the day "covered" if any bar exists, so it does not flag such holes.

Running tally (from 2026-11-05): ig_demo agree 1/3, mean slippage -4.1 pts over 2 fills; ig_live agree 0/3 (2 of the 3 misses fall in the 9 Nov paper data gap), mean slippage -0.6 pts over 1 fill.

Flag: ig_live took a live BUY at 09:40 NY (+32.7 pts) with no paper counterpart — paper feed missing those bars.

## 2026-11-10 (NY day) — checked 2026-11-11

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-10 New York
  no Ignition signal on either feed — agree

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-10 New York
  12:35 NY SELL IG only    paper close       nan  IG close   27452.7  lunch
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 0, no fills. ig_live both 0 / paper-only-while-live 0 / IG-only 1 (lunch skip, not taken), no fills.

Caveat: paper feed has gaps on 2026-11-10 UTC — no bars 16:00–16:55 UTC (11:00–11:55 NY) and 21:15–22:55 UTC. The 12:35 NY (17:35 UTC) bar itself is present on paper, so this IG-only signal is a feed difference, though the hour-earlier hole may affect paper's indicator state. Not a taken trade.

Running tally (from 2026-11-05): ig_demo agree 1/3, mean slippage -4.1 pts over 2 fills; ig_live agree 0/4 (2 of the 4 misses fall in the 9 Nov paper data gap; none of the 4 is a live-vs-paper disagreement on a trade paper took), mean slippage -0.6 pts over 1 fill.

## 2026-11-11 (NY day) — checked 2026-11-12

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-11 New York
  04:40 NY BUY  IG only    paper close       nan  IG close   28191.7  taken
  06:50 NY BUY  IG only    paper close       nan  IG close   28282.2  taken
  21:25 NY SELL IG only    paper close       nan  IG close   28225.1  ad_tue_wed
  21:35 NY SELL IG only    paper close       nan  IG close   28216.0  ad_tue_wed
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 04:40 NY side +1: filled 28193.3 vs IG signal close 28191.7 -> +1.6 pts against us; result +2.2 pts (ig_limit)
  IG fill 06:50 NY side +1: filled 28283.4 vs IG signal close 28282.2 -> +1.2 pts against us; result -2.3 pts (ig_stop)

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-11 New York
  no Ignition signal on either feed — agree
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 4 (2 taken, 2 ad_tue_wed skips), slippage +1.4 pts mean over 2 fills (against us). ig_live both 0 / paper-only-while-live 0 / IG-only 0, no fills.

Caveat: paper feed gaps on 2026-11-11 UTC — no bars 12:00–13:55 UTC (07:00–08:55 NY) and 21:15–22:55 UTC. The two taken demo BUYs (09:40 and 11:50 UTC) both have paper bars present (paper closes 28193.6 and 28284.1, within ~2 pts of IG), so those two are genuine feed disagreements — paper produced no signal on the same bars. The two 21:25/21:35 NY SELLs fall on 12 Nov UTC (02:25/02:35), which the paper file does not yet cover, so they are coverage, not disagreement.

Running tally (from 2026-11-05): ig_demo agree 1/7, mean slippage -1.35 pts over 4 fills; ig_live agree 0/4 (none a disagreement on a trade paper took), mean slippage -0.6 pts over 1 fill. Combined 1/11 signals — past the 10-signal mark and below 50%.

## 2026-11-12 (NY day) — checked 2026-11-13

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-12 New York
  02:40 NY SELL IG only    paper close       nan  IG close   28075.3  taken
  10:50 NY BUY  both       paper close   28348.8  IG close   28348.9  cooloff
  11:05 NY BUY  IG only    paper close       nan  IG close   28502.9  cooloff
  17:10 NY SELL IG only    paper close       nan  IG close   28283.5  ad_no_regime
  23:55 NY SELL IG only    paper close       nan  IG close   28271.2  ad_no_regime
  agreement: 1/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 02:40 NY side -1: filled 28072.2 vs IG signal close 28075.3 -> +3.1 pts against us; result -7.7 pts (session_end)
  paper trade 10:50 NY side +1: +119.4 pts (be)

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-12 New York
  10:50 NY BUY  paper only paper close   28348.8  IG close       nan  IG runner not running then (coverage, not a feed difference)
  14:20 NY SELL IG only    paper close       nan  IG close   28315.4  lunch
  agreement: 0/1 signals on both feeds while the IG runner was live (1 paper signals fell outside its sessions)
  IG fill 10:50 NY side +1: filled 28346.9 vs IG signal close 28348.5 -> -1.6 pts against us; result +10.7 pts (ig_limit)
  paper trade 10:50 NY side +1: +119.4 pts (be)
```

Day: ig_demo both 1 / paper-only-while-live 0 / IG-only 4 (1 taken, 3 skips), slippage +3.1 pts over 1 fill (against us). ig_live both 0 (script) / paper-only-while-live 0 / IG-only 1 (lunch skip), slippage -1.6 pts over 1 fill (in our favour).

Flag — script/runner mismatch: the script labels the ig_live 10:50 NY BUY "paper only, runner not running", but runs/ig_live/trades.csv shows the live runner opened that BUY at 15:50 UTC (IG signal close 28348.55, filled 28346.90). The bar is missing from runs/ig_live/signals.csv (only the 19:20 UTC lunch row is logged for 12 Nov), so the script's coverage test misfires. In substance live and paper agreed on this trade (same bar, same side, closes 0.25 pt apart). Outcome differed sharply: live +10.7 pts (ig_limit) vs paper +119.4 pts (be).

Running tally (from 2026-11-05): ig_demo agree 2/12, mean slippage -0.46 pts over 5 fills; ig_live agree 0/5 by script (1/6 counting the 10:50 BUY both runners took), mean slippage -1.1 pts over 2 fills. Combined 2/17 by script (3/18 adjusted) — still below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-13 (NY day) — checked 2026-11-14

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-13 New York
  04:45 NY SELL IG only    paper close       nan  IG close   28228.3  taken
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-13 New York
  no Ignition signal on either feed — agree
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 1; no fill. ig_live no signal on either feed (agree); no fill. Slippage: no fills today.

Notes: the paper feed has the 09:45 UTC bar (close 28229.3 vs IG 28228.3, 1 pt apart) but produced no signal, so this is a genuine feed disagreement, not coverage. The demo SELL is logged "taken" in runs/ig_demo/signals.csv, but the demo run log (commit 9cd53e5) says "SIGNAL SELL skipped — book exposure already at the 5x cap"; no row in runs/ig_demo/trades.csv and state.json ntr 0. So no order was placed — the signals.csv "taken" label is wrong for cap skips.

Running tally (from 2026-11-05): ig_demo agree 2/13, mean slippage -0.46 pts over 5 fills; ig_live agree 0/5 by script (1/6 counting the 12 Nov 10:50 BUY both runners took; no-signal days add nothing), mean slippage -1.1 pts over 2 fills. Combined 2/18 by script (3/19 adjusted) — still below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-16 (NY day) — checked 2026-11-17

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-16 New York
  14:30 NY SELL IG only    paper close       nan  IG close   27229.6  lunch
  16:50 NY SELL IG only    paper close       nan  IG close   27161.4  taken
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-16 New York
  16:50 NY SELL IG only    paper close       nan  IG close   27160.7  taken
  18:15 NY SELL IG only    paper close       nan  IG close   27212.1  ad_no_regime
  18:35 NY SELL IG only    paper close       nan  IG close   27131.8  ad_no_regime
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 16:50 NY side -1: filled 27159.2 vs IG signal close 27160.7 -> +1.5 pts against us; result -51.7 pts (ig_stop)
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 2 (1 "taken", 1 lunch skip); no demo fill (no row in runs/ig_demo/trades.csv for 16 Nov). ig_live both 0 / paper-only-while-live 0 / IG-only 3 (1 taken, 2 ad_no_regime skips); slippage +1.5 pts over 1 fill (against us).

Flag — taken live trade with no paper counterpart: the live 16:50 NY SELL (21:50 UTC) was filled and stopped for -51.7 pts. data_nq_cache/nq_5m.csv has no bars from 21:15 to 22:55 UTC on 16 Nov (21:10 then 23:00; the 22:00–23:00 UTC hour is the normal CME halt, but 21:15–21:55 is a paper-feed gap). So the paper record could not have seen this bar — a paper-data coverage hole, not a confirmed signal difference. The demo "taken" 21:50 SELL has no trade row, consistent with the cap-skip mislabel noted on 13 Nov.

Running tally (from 2026-11-05): ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 0/8 by script (1/9 counting the 12 Nov 10:50 BUY both runners took), mean slippage -0.23 pts over 3 fills. Combined 2/23 by script (3/24 adjusted) — still below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-17 (NY day) — checked 2026-11-18

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-17 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-17 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```

Comparison not possible: data_nq_cache/nq_5m.csv still ends 2026-11-16 23:55 UTC at 09:05 UTC on 18 Nov (re-pulled after a 10-minute wait). The last "paper books" commit touching it is 4d4a4c8 (17 Nov); today only "paper books 15-16" (d9c0409) landed, which does not touch the NQ cache — so the 18 Nov 07:23 paper run appears not to have pushed bars.

IG side only (for the record, not scored): ig_demo logged no 17 Nov signals. ig_live logged 6 signals — 04:25 UTC SELL taken; 05:00, 08:15 UTC SELL and 22:05, 22:25, 22:40 UTC BUY all skipped ad_tue_wed.
Live fill 04:25 UTC SELL: filled 27255.40 vs IG signal close 27258.30 -> +2.9 pts against us; result -45.9 pts (ig_stop). Within the 10-pt threshold.

Running tally (from 2026-11-05), unchanged pending paper bars for 17 Nov: ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 0/8 by script (1/9 adjusted), mean slippage -0.23 pts over 3 scored fills (0.55 pts over 4 including today's unscored +2.9). Combined 2/23 by script (3/24 adjusted) — still below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-17 (NY day, catch-up) and 2026-11-18 (NY day) — checked 2026-11-19

Paper bars now run to 2026-11-18 23:55 UTC, so 17 Nov is scored as well.

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-17 New York
  no Ignition signal on either feed — agree

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-17 New York
  00:00 NY SELL IG only    paper close       nan  IG close   27258.7  ad_tue_wed
  03:15 NY SELL IG only    paper close       nan  IG close   27194.0  ad_tue_wed
  17:05 NY BUY  IG only    paper close       nan  IG close   27092.6  ad_tue_wed
  17:25 NY BUY  IG only    paper close       nan  IG close   27150.6  ad_tue_wed
  17:40 NY BUY  IG only    paper close       nan  IG close   27327.8  ad_tue_wed
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)

IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-18 New York
  no Ignition signal on either feed — agree

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-18 New York
  00:10 NY BUY  IG only    paper close       nan  IG close   27123.4  ad_tue_wed
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```

17 Nov: ig_demo both 0 / paper-only 0 / IG-only 0. ig_live both 0 / paper-only-while-live 0 / IG-only 5 (all ad_tue_wed skips, none taken). The 04:25 UTC live SELL fill noted on 18 Nov is 23:25 NY on 16 Nov, so it is not in this NY day.
18 Nov: ig_demo both 0 / paper-only 0 / IG-only 0. ig_live both 0 / paper-only-while-live 0 / IG-only 1 (ad_tue_wed skip). No fills on either runner (no 18 Nov rows in runs/ig_*/trades.csv).

Running tally (from 2026-11-05): ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 0/14 by script (1/15 adjusted), mean slippage -0.23 pts over 3 scored fills (0.55 over 4 incl. the unscored 16 Nov 23:25 NY +2.9). Combined 2/29 by script (3/30 adjusted) — still below 50% past the 10-signal mark. Every unmatched signal in these two days is IG-only and was skipped by the ad_tue_wed filter, i.e. the paper feed printed no Ignition signal at all. (Sign convention: positive slippage = against us.)

## 2026-11-19 (NY day) — checked 2026-11-20

Paper bars run to 2026-11-19 23:55 UTC.

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-19 New York
  11:50 NY SELL paper only paper close   27051.5  IG close       nan  IG runner not running then (coverage, not a feed difference)
  agreement: 0/0 signals on both feeds while the IG runner was live (1 paper signals fell outside its sessions)
  paper trade 11:50 NY side -1: +268.8 pts (be)

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-19 New York
  08:05 NY BUY  IG only    paper close       nan  IG close   27719.2  ad_no_coil
  10:30 NY SELL IG only    paper close       nan  IG close   27145.0  ad_no_regime
  11:50 NY SELL both       paper close   27051.5  IG close   27050.5  ad_no_coil
  18:20 NY SELL IG only    paper close       nan  IG close   26428.0  ad_no_coil
  agreement: 1/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  paper trade 11:50 NY side -1: +268.8 pts (be)
```

Day: ig_demo both 0 / paper-only-while-live 0 / IG-only 0 (runner down — see below). ig_live both 1 / paper-only-while-live 0 / IG-only 3 (all filter skips, none taken). No Ignition fills on either runner (no 19 Nov rows in runs/ig_*/trades.csv), so no slippage today.

Flag — taken-trade disagreement: the 11:50 NY (16:50 UTC) SELL printed on both feeds (closes 1 pt apart) and paper took it for +268.8 pts, but ig_live skipped it on the ad_no_coil filter. Feeds agree; the live add-on filter is what dropped a paper-taken winner.

Flag — demo runner down: no ig_demo commit since 2026-11-16 21:59 UTC (4e27a5e) and no demo bars after 16 Nov. runs/ig_demo/last_error.txt holds a traceback ending `error.public-api.exceeded-account-historical-data-allowance`. The 17/18 Nov demo "no signal on either feed — agree" lines above therefore reflect no demo coverage, not agreement.

Side note (not Ignition): ig_live spike engine SELL NQ 17:00 UTC, 26712.3 -> 26941.1, -228.8 pts (-£13.73), ig_stop_or_limit.

Running tally (from 2026-11-05): ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 1/18 by script (2/19 adjusted), mean slippage -0.23 pts over 3 scored fills. Combined 3/33 by script (4/34 adjusted) — still below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-20 (NY day) — checked 2026-11-21 09:05 UTC

Paper bars still end 2026-11-19 23:55 UTC: the Saturday paper run had not pushed by 09:03 UTC (waited 10 min and pulled again, as specified). The comparison could not be run yet.

```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-20 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update

IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-20 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```

IG side only (from runs/ig_live/signals.csv and trades.csv), not compared with paper:
- ig_live printed 5 Ignition signals: 07:15 UTC SELL taken, 07:55 UTC SELL taken, 10:45 SELL ad_no_regime, 17:00 SELL ad_no_coil, 20:50 SELL ad_no_coil.
- Live fills: 07:15 SELL signal close 26244.3, fill 26236.9 → slippage +7.4 pts, exit ig_limit +46.5 pts. 07:55 SELL signal close 26307.3, fill 26304.4 → slippage +2.9 pts, exit ig_stop −65.7 pts. Neither more than 10 pts worse.
- ig_demo: still no commit since 2026-11-16 21:59 UTC; last_error.txt still ends `error.public-api.exceeded-account-historical-data-allowance`.

Day tally: pending (paper feed missing) — to be scored by the next run, or by rerunning `python src/ig_vs_paper.py 2026-11-20 ig_live` once the paper bars land.

Running tally (from 2026-11-05), agreement unchanged pending 20 Nov: ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 1/18 by script (2/19 adjusted), mean slippage +1.91 pts over 5 scored fills (+2.07 over all 6 incl. 17 Nov 04:25 UTC). Combined 3/33 by script (4/34 adjusted) — still below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-23 (NY day) — checked 2026-11-24 09:10 UTC; also re-scores 2026-11-20

Paper bars (data_nq_cache/nq_5m.csv) still end 2026-11-22 23:55 UTC. Waited 10 min and pulled again: unchanged. Today's "paper books 2026-11-24" commit (08:08 UTC) did not advance the NQ cache, so 23 Nov cannot be compared yet.

```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-23 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-23 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```

IG side only for 23 Nov (not compared with paper):
- ig_live: 4 Ignition signals (02:15, 22:00, 22:05, 22:10 UTC SELL), all skipped ad_no_regime. No Ignition fills.
- ig_demo: runner is back (signals logged 23 Nov; last demo commit 2026-11-24 07:24 UTC). 8 signals: 13:30 UTC SELL ad_no_coil; 21:50 UTC BUY **taken** (close 26748.40); 22:15–22:55 UTC six BUYs ad_no_regime. The 21:50 taken signal has no row in runs/ig_demo/trades.csv and state.json has reset for 24 Nov, so no fill or result could be scored.

Re-run of 2026-11-20 now that the paper bars cover it:

```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-20 New York
  02:15 NY SELL IG only    paper close       nan  IG close   26244.3  taken
  02:55 NY SELL IG only    paper close       nan  IG close   26307.3  taken
  05:45 NY SELL IG only    paper close       nan  IG close   26229.2  ad_no_regime
  12:00 NY SELL IG only    paper close       nan  IG close   25473.9  ad_no_coil
  15:50 NY SELL IG only    paper close       nan  IG close   25062.3  ad_no_coil
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 02:15 NY side -1: filled 26236.9 vs IG signal close 26244.3 -> +7.4 pts against us; result +46.5 pts (ig_limit)
  IG fill 02:55 NY side -1: filled 26304.4 vs IG signal close 26307.3 -> +2.9 pts against us; result -65.7 pts (ig_stop)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-20 New York
  no Ignition signal on either feed — agree
```

20 Nov: ig_live both 0 / paper-only-while-live 0 / IG-only 5. Flag — taken-trade disagreement: ig_live took two live SELLs (02:15 and 02:55 NY, net −19.2 pts) that the paper feed never signalled. Neither fill was more than 10 pts worse than its signal.

Running tally (from 2026-11-05): ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 1/23 by script (2/24 adjusted), mean slippage +1.91 pts over 5 scored fills. Combined 3/38 by script (4/39 adjusted) — below 50% past the 10-signal mark. 23 Nov pending paper bars. (Sign convention: positive slippage = against us.)

## 2026-11-24 (NY day) — checked 2026-11-25 ~09:20 UTC; 23 Nov still pending

Paper bars (data_nq_cache/nq_5m.csv) still end 2026-11-22 23:55 UTC (last data_nq_cache commit 2026-11-23 14:44 UTC). Waited 10 min and pulled again: unchanged. No "paper books" daily commit since 2026-11-23 08:57 UTC, so neither 23 nor 24 Nov can be compared — paper feed now three NY days behind.

```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-24 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-24 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-23 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-23 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```

IG side only for 24 Nov NY (from signals.csv; not compared with paper):
- ig_live: 6 Ignition signals — SELL 08:25, 10:45 UTC; BUY 22:25, 22:30 UTC; SELL 01:15, 03:45 UTC (25 Nov) — all skipped ad_tue_wed. No rows in trades.csv for 23–25 Nov; no fills.
- ig_demo: 5 Ignition SELL signals — 08:25, 08:55, 10:45, 12:00, 13:25 UTC — all skipped ad_tue_wed. No fills. Demo runner active (last commit 2026-11-25 06:08 UTC).
- Both runners' last_error.txt end `error.public-api.exceeded-account-historical-data-allowance` (IG historical-data allowance).

Day tally: pending (paper feed missing). No taken trades on either IG book, so no slippage to add.

Running tally (from 2026-11-05), unchanged: ig_demo agree 2/15, mean slippage -0.46 pts over 5 fills; ig_live agree 1/23 by script (2/24 adjusted), mean slippage +1.91 pts over 5 scored fills as carried in the 23 Nov entry (note: unclear from the log whether the 20 Nov live fills, +7.4 and +2.9, are inside that figure; if not, it would be +2.84 over 7 — to be reconciled). Combined 3/38 by script (4/39 adjusted) — below 50% past the 10-signal mark. 23 and 24 Nov pending paper bars. (Sign convention: positive slippage = against us.)

## 2026-11-23 and 2026-11-24 (NY days, now compared); 2026-11-25 pending — checked 2026-11-26 ~09:15 UTC

Paper bars now end 2026-11-24 23:55 UTC (paper books commit 2026-11-25 09:38 UTC). Waited 10 min and pulled again: no 25 Nov bars, so 25 Nov stays pending.

```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-23 New York
  17:00 NY SELL IG only    paper close       nan  IG close   26749.7  ad_no_regime
  17:05 NY SELL IG only    paper close       nan  IG close   26741.8  ad_no_regime
  17:10 NY SELL IG only    paper close       nan  IG close   26744.5  ad_no_regime
  19:30 NY SELL IG only    paper close       nan  IG close   26722.0  ad_no_coil
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-23 New York
  08:30 NY SELL IG only    paper close       nan  IG close   25846.2  ad_no_coil
  16:50 NY BUY  IG only    paper close       nan  IG close   26748.4  taken
  17:15 NY BUY  IG only    paper close       nan  IG close   26756.8  ad_no_regime
  17:20 NY BUY  IG only    paper close       nan  IG close   26760.7  ad_no_regime
  17:25 NY BUY  IG only    paper close       nan  IG close   26768.0  ad_no_regime
  17:30 NY BUY  IG only    paper close       nan  IG close   26775.5  ad_no_regime
  17:35 NY BUY  IG only    paper close       nan  IG close   26787.9  ad_no_regime
  17:55 NY BUY  IG only    paper close       nan  IG close   26796.5  ad_no_regime
  agreement: 0/8 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-24 New York
  03:25 NY SELL IG only    paper close       nan  IG close   26645.2  ad_tue_wed
  05:45 NY SELL IG only    paper close       nan  IG close   26259.0  ad_tue_wed
  17:25 NY BUY  IG only    paper close       nan  IG close   26254.2  ad_tue_wed
  17:30 NY BUY  IG only    paper close       nan  IG close   26264.0  ad_tue_wed
  20:15 NY SELL IG only    paper close       nan  IG close   26124.2  ad_tue_wed
  22:45 NY SELL IG only    paper close       nan  IG close   25928.6  ad_tue_wed
  agreement: 0/6 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-24 New York
  03:25 NY SELL IG only    paper close       nan  IG close   26645.3  ad_tue_wed
  03:55 NY SELL IG only    paper close       nan  IG close   26537.8  ad_tue_wed
  05:45 NY SELL IG only    paper close       nan  IG close   26257.4  ad_tue_wed
  07:00 NY SELL IG only    paper close       nan  IG close   26298.8  ad_tue_wed
  08:25 NY SELL IG only    paper close       nan  IG close   26140.0  ad_tue_wed
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-25 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-25 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```

23 Nov: ig_live both 0 / paper-only-while-live 0 / IG-only 4 (none taken). ig_demo both 0 / paper-only 0 / IG-only 8; one marked taken (BUY 16:50 NY) but runs/ig_demo/trades.csv has no row after 12 Nov, so no fill recorded — possibly blocked by the IG error below. Demo only, not live.
24 Nov: ig_live both 0 / paper-only 0 / IG-only 6; ig_demo both 0 / paper-only 0 / IG-only 5. All skipped ad_tue_wed. No fills.
Both runners' last_error.txt still end `error.public-api.exceeded-account-historical-data-allowance`.

Slippage reconciled from runs/ig_live/trades.csv (fills since 5 Nov, (IG fill − IG signal close) × side): -0.6, -1.6, +1.5, +2.9, +7.4, +2.9 → mean +2.07 pts over 6 fills (includes the two 20 Nov fills). No new fills on 23–24 Nov on either book.

Running tally (from 2026-11-05): ig_demo agree 2/28, mean slippage -0.46 pts over 5 fills; ig_live agree 1/33 by script (2/34 adjusted), mean slippage +2.07 pts over 6 fills. Combined 3/61 by script (4/62 adjusted) — below 50% past the 10-signal mark. 25 Nov pending paper bars. (Sign convention: positive slippage = against us.)

## 2026-11-25 (NY) — checked 2026-11-27 (26 Nov Thanksgiving: no paper bars, cash closed)
```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-25 New York
  09:30 NY SELL IG only    paper close       nan  IG close   25157.5  ad_tue_wed
  09:40 NY SELL IG only    paper close       nan  IG close   25010.9  ad_tue_wed
  17:15 NY BUY  IG only    paper close       nan  IG close   25969.3  ad_tue_wed
  17:25 NY BUY  IG only    paper close       nan  IG close   25979.7  ad_tue_wed
  17:30 NY BUY  IG only    paper close       nan  IG close   25991.8  ad_tue_wed
  17:35 NY BUY  IG only    paper close       nan  IG close   26006.0  ad_tue_wed
  17:45 NY BUY  IG only    paper close       nan  IG close   26018.2  ad_tue_wed
  17:50 NY BUY  IG only    paper close       nan  IG close   26023.7  ad_tue_wed
  18:50 NY BUY  IG only    paper close       nan  IG close   26069.5  ad_tue_wed
  agreement: 0/9 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-25 New York
  00:20 NY SELL IG only    paper close       nan  IG close   25850.4  ad_tue_wed
  06:50 NY SELL IG only    paper close       nan  IG close   25511.2  ad_tue_wed
  09:30 NY SELL IG only    paper close       nan  IG close   25160.8  ad_tue_wed
  17:15 NY BUY  IG only    paper close       nan  IG close   25969.3  ad_tue_wed
  17:30 NY BUY  IG only    paper close       nan  IG close   25989.2  ad_tue_wed
  17:35 NY BUY  IG only    paper close       nan  IG close   26003.3  ad_tue_wed
  17:40 NY BUY  IG only    paper close       nan  IG close   26008.1  ad_tue_wed
  17:45 NY BUY  IG only    paper close       nan  IG close   26015.4  ad_tue_wed
  agreement: 0/8 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```

25 Nov: ig_live both 0 / paper-only-while-live 0 / IG-only 9; ig_demo both 0 / paper-only 0 / IG-only 8. All skipped ad_tue_wed. No fills on either book (ig_live trades.csv last row 20 Nov, ig_demo 12 Nov).
Both runners' last_error.txt still end `error.public-api.exceeded-account-historical-data-allowance`.

Running tally (from 2026-11-05): ig_demo agree 2/36, mean slippage -0.46 pts over 5 fills; ig_live agree 1/42 by script (2/43 adjusted), mean slippage +2.07 pts over 6 fills. Combined 3/78 by script (4/79 adjusted) — below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-27 (NY) — checked 2026-11-28 ~09:05 UTC (paper bars not yet pushed)
```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-27 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-27 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
data_nq_cache/nq_5m.csv still ends 2026-11-26 23:55 UTC after a 10-minute wait and re-pull (the paper run has pushed ~09:17 UTC on recent days). Agreement for 27 Nov pending.

New fills on 27 Nov from trades.csv:
- ig_live: BUY opened 04:30 UTC, paper_entry 26700.30, IG fill 26701.30 (+1.0 pts), exit 26742.50 ig_limit, +41.20 pts.
- ig_live: BUY opened 20:15 UTC, paper_entry 26705.50, IG fill 26706.90 (+1.4 pts), exit 26704.90 session_end, -2.00 pts.
- ig_demo: BUY opened 2026-11-27T02:49, paper_entry nan, IG fill 26627.70, exit 26652.60 ig_limit, +24.90 pts — no signal price recorded, so no slippage figure.
Both runners' last_error.txt still end `error.public-api.exceeded-account-historical-data-allowance`.

Running tally (from 2026-11-05; 27 Nov signals not yet counted): ig_demo agree 2/36, mean slippage -0.46 pts over 5 fills; ig_live agree 1/42 by script (2/43 adjusted), mean slippage +1.86 pts over 8 fills (-0.6, -1.6, +1.5, +2.9, +7.4, +2.9, +1.0, +1.4). Combined 3/78 by script (4/79 adjusted) — below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-11-27 and 2026-11-30 (NY days) — checked 2026-12-01 ~08:55 UTC
```
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-27 New York
  12:50 NY BUY  IG only    paper close       nan  IG close   26593.8  lunch
  13:20 NY BUY  IG only    paper close       nan  IG close   26710.3  ad_no_regime
  15:15 NY BUY  IG only    paper close       nan  IG close   26705.5  taken
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 15:15 NY side +1: filled 26706.9 vs IG signal close 26705.5 -> +1.4 pts against us; result -2.0 pts (session_end)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-27 New York
  12:50 NY BUY  IG only    paper close       nan  IG close   26586.2  ad_no_regime
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-11-30 New York
  15:30 NY BUY  paper only paper close   27099.5  IG close       nan  IG runner was live, its feed gave no signal
  17:20 NY SELL IG only    paper close       nan  IG close   27038.0  drift_pause
  17:35 NY SELL IG only    paper close       nan  IG close   27036.4  drift_pause
  17:40 NY SELL IG only    paper close       nan  IG close   27017.5  drift_pause
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  paper trade 15:30 NY side +1: +0.5 pts (be)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-11-30 New York
  15:30 NY BUY  paper only paper close   27099.5  IG close       nan  IG runner was live, its feed gave no signal
  17:20 NY SELL IG only    paper close       nan  IG close   27037.4  wide_spread
  17:35 NY SELL IG only    paper close       nan  IG close   27035.5  wide_spread
  17:40 NY SELL IG only    paper close       nan  IG close   27017.3  wide_spread
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  paper trade 15:30 NY side +1: +0.5 pts (be)
```

27 Nov (now scored): ig_live both 0 / paper-only-while-live 0 / IG-only 3 (one taken, 15:15 NY, +1.4 pts slippage, already in tally); ig_demo both 0 / 0 / 1.
30 Nov: both runners — both 0 / paper-only-while-live 1 (15:30 NY BUY, paper +0.5 pts be; IG feed gave no signal) / IG-only 3 SELLs (ig_live skipped drift_pause, ig_demo skipped wide_spread). No new fills on either book (ig_live trades.csv last row 27 Nov, ig_demo 27 Nov).
Both runners' last_error.txt still end `error.public-api.exceeded-account-historical-data-allowance`.

Running tally (from 2026-11-05): ig_demo agree 2/41, mean slippage -0.46 pts over 5 fills; ig_live agree 1/49 by script (2/50 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/90 by script (4/91 adjusted) — below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-12-01 (NY day) — checked 2026-12-02 ~09:05 UTC
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-01 New York
  01:35 NY SELL IG only    paper close       nan  IG close   27012.4  ad_tue_wed
  17:20 NY SELL IG only    paper close       nan  IG close   27483.1  wide_spread
  17:25 NY SELL IG only    paper close       nan  IG close   27466.8  wide_spread
  17:30 NY SELL IG only    paper close       nan  IG close   27453.1  wide_spread
  17:35 NY SELL IG only    paper close       nan  IG close   27408.9  wide_spread
  17:40 NY SELL IG only    paper close       nan  IG close   27389.2  wide_spread
  17:50 NY SELL IG only    paper close       nan  IG close   27375.8  wide_spread
  agreement: 0/7 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-01 New York
  01:35 NY SELL IG only    paper close       nan  IG close   27011.3  drift_pause
  17:40 NY SELL IG only    paper close       nan  IG close   27391.7  drift_pause
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```

1 Dec: ig_demo both 0 / paper-only-while-live 0 / IG-only 7 SELLs (all skipped: 1 ad_tue_wed, 6 wide_spread); ig_live both 0 / 0 / IG-only 2 SELLs (both skipped drift_pause). Paper feed gave no signal. No new fills (ig_live trades.csv last row 27 Nov, ig_demo 27 Nov).
Both runners' last_error.txt still end `error.public-api.exceeded-account-historical-data-allowance` (runner fix pushed 2 Dec 08:41 UTC, not yet exercised in a session).

Running tally (from 2026-11-05): ig_demo agree 2/48, mean slippage -0.46 pts over 5 fills; ig_live agree 1/51 by script (2/52 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/99 by script (4/100 adjusted) — below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-12-02 (NY day) — checked 2026-12-03 ~08:55 UTC
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-02 New York
  17:45 NY SELL IG only    paper close       nan  IG close   27313.2  wide_spread
  17:55 NY SELL IG only    paper close       nan  IG close   27315.4  wide_spread
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-02 New York
  17:05 NY SELL IG only    paper close       nan  IG close   27318.7  drift_pause
  17:20 NY SELL IG only    paper close       nan  IG close   27317.8  drift_pause
  17:35 NY SELL IG only    paper close       nan  IG close   27316.9  drift_pause
  17:40 NY SELL IG only    paper close       nan  IG close   27313.0  drift_pause
  17:55 NY SELL IG only    paper close       nan  IG close   27313.9  drift_pause
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```

2 Dec: ig_demo both 0 / paper-only-while-live 0 / IG-only 2 SELLs (both skipped wide_spread); ig_live both 0 / 0 / IG-only 5 SELLs (all skipped drift_pause). Paper feed gave no signal. No new fills (ig_live trades.csv last row 27 Nov, ig_demo 27 Nov).
last_error.txt files unchanged since 10 Nov (demo) and 23 Nov (live) — both runners committed runs at 07:49 UTC 3 Dec, so the allowance traceback is stale, not a new failure.

Running tally (from 2026-11-05): ig_demo agree 2/50, mean slippage -0.46 pts over 5 fills; ig_live agree 1/56 by script (2/57 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/106 by script (4/107 adjusted) — below 50% past the 10-signal mark. (Sign convention: positive slippage = against us.)

## 2026-12-03 (NY day) — checked 2026-12-04 ~09:10 UTC — PAPER SIDE PENDING
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-03 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-03 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```

Paper feed not updated: `data_nq_cache/nq_5m.csv` still ends 2026-12-02 23:55 UTC at 08:54 and again at ~09:07 UTC 4 Dec (waited 10 min, pulled again). No "paper books" commit for 4 Dec yet (3 Dec's landed 08:53 UTC). Comparison cannot be made; re-run `python src/ig_vs_paper.py 2026-12-03 ig_demo|ig_live` once the bars land.
IG side from signals.csv (NY day 3 Dec): ig_demo 6 signals, none taken (09:15 SELL ad_no_coil, 11:55 SELL ad_no_coil, 22:10 BUY wide_spread, 22:25 BUY wide_spread, 23:40 BUY ad_no_coil, 23:45 BUY ad_no_coil — bar times UTC); ig_live 5 signals, none taken (22:05, 22:10, 22:25, 23:40, 23:45 UTC BUY, all drift_pause). No new fills (trades.csv last rows 27 Nov on both). ig_demo has no bars_2026-12-03.csv; ig_live has one.

Running tally unchanged pending paper data: ig_demo agree 2/50, mean slippage -0.46 pts over 5 fills; ig_live agree 1/56 by script (2/57 adjusted), mean slippage +1.86 pts over 8 fills. If 3 Dec paper gives no signal, it adds 6 demo / 5 live IG-only (demo 2/56, live 1/61). (Sign convention: positive slippage = against us.)

## 2026-12-03 (NY day, completed) and 2026-12-04 (NY day) — checked 2026-12-05 ~09:05 UTC
3 Dec paper bars landed with the 5 Dec 08:43 UTC "paper books" commit; 3 Dec comparison now complete:
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-03 New York
  04:15 NY SELL IG only    paper close       nan  IG close   27344.9  ad_no_coil
  06:55 NY SELL IG only    paper close       nan  IG close   27113.5  ad_no_coil
  11:00 NY BUY  paper only paper close   27680.4  IG close       nan  IG runner was live, its feed gave no signal
  17:10 NY BUY  IG only    paper close       nan  IG close   27640.0  wide_spread
  17:25 NY BUY  IG only    paper close       nan  IG close   27645.1  wide_spread
  18:40 NY BUY  IG only    paper close       nan  IG close   27578.0  ad_no_coil
  18:45 NY BUY  IG only    paper close       nan  IG close   27584.6  ad_no_coil
  agreement: 0/7 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  paper trade 11:00 NY side +1: +0.5 pts (be)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-03 New York
  11:00 NY BUY  paper only paper close   27680.4  IG close       nan  IG runner not running then (coverage, not a feed difference)
  17:05 NY BUY  IG only    paper close       nan  IG close   27627.0  drift_pause
  17:10 NY BUY  IG only    paper close       nan  IG close   27643.8  drift_pause
  17:25 NY BUY  IG only    paper close       nan  IG close   27647.9  drift_pause
  18:40 NY BUY  IG only    paper close       nan  IG close   27580.0  drift_pause
  18:45 NY BUY  IG only    paper close       nan  IG close   27587.7  drift_pause
  agreement: 0/5 signals on both feeds while the IG runner was live (1 paper signals fell outside its sessions)
  paper trade 11:00 NY side +1: +0.5 pts (be)
```
3 Dec: ig_demo both 0 / paper-only-while-live 1 (11:00 NY BUY, paper +0.5 be) / IG-only 6 (all skipped: 4 ad_no_coil, 2 wide_spread); ig_live both 0 / paper-only 0 while live (11:00 BUY fell outside its session) / IG-only 5 BUYs (all drift_pause). No fills.

4 Dec — PAPER SIDE PENDING:
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-04 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-04 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
`data_nq_cache/nq_5m.csv` ends 2026-12-03 23:55 UTC at 08:54 and again at ~09:04 UTC 5 Dec (waited 10 min, pulled again); the paper feed is running a day behind. Re-run `python src/ig_vs_paper.py 2026-12-04 ig_demo|ig_live` once the bars land.
IG side from signals.csv (4 Dec): ig_demo 1 signal, 14:00 UTC BUY at 27135.4, not taken (ad_no_coil); ig_live 1 signal, 14:00 UTC BUY at 27134.3, not taken (drift_pause). No new fills (trades.csv last rows 27 Nov on both). Both runners committed 4 Dec evening (demo 21:42, live 21:00 UTC); last_error.txt unchanged since 10 Nov (demo) / 23 Nov (live) — stale.

Running tally (from 2026-11-05, through 3 Dec): ig_demo agree 2/57, mean slippage -0.46 pts over 5 fills; ig_live agree 1/61 by script (2/62 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/118 by script (4/119 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). (Sign convention: positive slippage = against us.)

## 2026-12-04 (NY day, completed) and 2026-12-07 (NY day) — checked 2026-12-08 ~09:05 UTC
4 Dec paper bars landed with the 7 Dec 08:53 UTC "paper books" commit; 7 Dec bars (to 21:10 UTC) landed by 09:03 UTC 8 Dec (waited ~10 min, pulled again). No log section was written on 7 Dec, so 4 Dec is completed here.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-04 New York
  09:00 NY BUY  IG only    paper close       nan  IG close   27135.4  ad_no_coil
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-04 New York
  09:00 NY BUY  IG only    paper close       nan  IG close   27134.3  drift_pause
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-07 New York
  15:15 NY SELL IG only    paper close       nan  IG close   26416.0  taken
  17:05 NY BUY  IG only    paper close       nan  IG close   26467.9  wide_spread
  17:10 NY BUY  IG only    paper close       nan  IG close   26469.7  wide_spread
  17:20 NY BUY  IG only    paper close       nan  IG close   26489.9  wide_spread
  17:30 NY BUY  IG only    paper close       nan  IG close   26523.5  wide_spread
  17:40 NY BUY  IG only    paper close       nan  IG close   26526.1  wide_spread
  agreement: 0/6 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 15:37 NY side +1: filled 26391.4 vs IG signal close nan -> +nan pts against us; result +146.9 pts (ig_limit)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-07 New York
  00:00 NY SELL IG only    paper close       nan  IG close   26732.5  drift_pause
  02:20 NY SELL IG only    paper close       nan  IG close   26749.6  drift_pause
  04:20 NY BUY  IG only    paper close       nan  IG close   26916.0  drift_pause
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
4 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 1 (skipped, ad_no_coil); ig_live both 0 / paper-only 0 / IG-only 1 (drift_pause). No fills.
7 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 6 (15:15 NY SELL, 5 BUYs skipped wide_spread); ig_live both 0 / paper-only 0 / IG-only 3 (all drift_pause). Sunday-evening signals (demo 03:05 UTC SELL "taken", live 02:10 UTC SELL drift_pause) fall in NY day 6 Dec, which has no paper session, and are not counted.

Notes on ig_demo 7 Dec (demo only, no live money involved):
- The 15:15 NY (20:15 UTC) SELL is labelled `taken` in signals.csv, but the 7 Dec 19:25 job log says "SIGNAL SELL skipped — book exposure already at the 5x cap". No Ignition position opened from it; the label is wrong.
- trades.csv gained a row `2026-12-07T20:37:38 → 2026-12-08T02:12:33, side +1, paper_entry nan, IG 26391.4 → 26538.3, +146.9 pts, ig_limit`. It has no Ignition signal behind it (no BUY signal near 20:37 UTC; the only signal then was the skipped SELL). The 8 Dec 01:59 job "recovered open position" ×3 and then booked this close to the Ignition day P&L (state.json dpl +146.9, ntr 0) — it looks like another engine's position (range/overnight) closed by its IG limit and booked to the Ignition book, the same kind of cross-booking the 11 Nov fix was meant to stop. Excluded from slippage (no signal close).
- IG history allowance is exhausted on the demo account (`exceeded-account-historical-data-allowance` on every market at the 7 Dec 08:02 and 13:45 job starts); runner fell back to cache + own bars. last_error.txt on both runners is still the stale 10 Nov / 23 Nov traceback.

Running tally (from 2026-11-05, through 7 Dec): ig_demo agree 2/64, mean slippage -0.46 pts over 5 fills; ig_live agree 1/65 by script (2/66 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/129 by script (4/130 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-08 (NY day) — checked 2026-12-09 ~09:05 UTC
`data_nq_cache/nq_5m.csv` still ends 2026-12-07 21:10 UTC at ~08:45 UTC, again at ~08:55 UTC (waited 10 min, pulled again) and at 09:05 UTC. No "paper books" commit yet today (last: 8 Dec 09:01 UTC; recent ones landed 08:53–09:22 UTC, so not yet overdue). 8 Dec cannot be compared; re-run `python src/ig_vs_paper.py 2026-12-08 ig_demo|ig_live` once the bars land.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-08 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-08 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
IG side from signals.csv (8 Dec NY day): ig_demo 5 signals: 12:00 UTC SELL 26616.3 (ad_tue_wed), 22:20/22:25/22:30/22:45 UTC BUYs 26663.0–26671.2 (all wide_spread); none taken. ig_live 5 signals at the same bars: 12:00 UTC SELL 26613.3, 22:20–22:45 UTC BUYs 26662.3–26671.1, all drift_pause; none taken. No new live fills (ig_live trades.csv last row 27 Nov). last_error.txt on both runners unchanged in git since 10 Nov (demo) / 23 Nov (live) — stale.

Note on ig_demo (demo only, no live money): trades.csv now books the same 7 Dec 20:37 UTC BUY position (no Ignition signal, paper_entry nan, IG entry ~26391) three times — closed 8 Dec 02:12 (+146.9, ig_limit), 08:01 (+245.8, ig_limit) and 13:37 UTC (+176.1, ig_limit). Same cross-booking issue as noted for 7 Dec, now repeated. Excluded from slippage (no signal close).

Running tally (from 2026-11-05, through 7 Dec — unchanged, 8 Dec not yet comparable): ig_demo agree 2/64, mean slippage -0.46 pts over 5 fills; ig_live agree 1/65 by script (2/66 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/129 by script (4/130 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-08 and 2026-12-09 (NY days) — checked 2026-12-10
Paper bars landed (`data_nq_cache/nq_5m.csv` ends 2026-12-09 21:10 UTC; "paper books 2026-12-10" commit present). 8 Dec re-run now that its bars exist.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-08 New York
  07:00 NY SELL IG only    paper close       nan  IG close   26616.3  ad_tue_wed
  10:55 NY SELL paper only paper close   26485.4  IG close       nan  IG runner was live, its feed gave no signal
  17:20 NY BUY  IG only    paper close       nan  IG close   26663.0  wide_spread
  17:25 NY BUY  IG only    paper close       nan  IG close   26668.7  wide_spread
  17:30 NY BUY  IG only    paper close       nan  IG close   26671.2  wide_spread
  17:45 NY BUY  IG only    paper close       nan  IG close   26667.3  wide_spread
  agreement: 0/6 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  paper trade 10:55 NY side -1: -74.0 pts (stop)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-08 New York
  07:00 NY SELL IG only    paper close       nan  IG close   26613.3  drift_pause
  10:55 NY SELL paper only paper close   26485.4  IG close       nan  IG runner was live, its feed gave no signal
  17:20 NY BUY  IG only    paper close       nan  IG close   26662.3  drift_pause
  17:25 NY BUY  IG only    paper close       nan  IG close   26667.2  drift_pause
  17:30 NY BUY  IG only    paper close       nan  IG close   26671.1  drift_pause
  17:45 NY BUY  IG only    paper close       nan  IG close   26666.7  drift_pause
  agreement: 0/6 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  paper trade 10:55 NY side -1: -74.0 pts (stop)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-09 New York
  00:15 NY SELL IG only    paper close       nan  IG close   26376.0  ad_tue_wed
  17:00 NY BUY  IG only    paper close       nan  IG close   26930.8  wide_spread
  17:20 NY BUY  IG only    paper close       nan  IG close   26911.5  wide_spread
  17:25 NY BUY  IG only    paper close       nan  IG close   26911.8  wide_spread
  17:30 NY BUY  IG only    paper close       nan  IG close   26956.9  wide_spread
  17:35 NY BUY  IG only    paper close       nan  IG close   26971.5  wide_spread
  17:40 NY BUY  IG only    paper close       nan  IG close   26985.3  wide_spread
  17:45 NY BUY  IG only    paper close       nan  IG close   27022.3  wide_spread
  18:30 NY BUY  IG only    paper close       nan  IG close   26960.0  ad_tue_wed
  agreement: 0/9 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 15:37 NY side +1: filled 26437.6 vs IG signal close nan -> +nan pts against us; result +518.2 pts (ig_limit)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-09 New York
  17:00 NY BUY  IG only    paper close       nan  IG close   26930.1  drift_pause
  17:25 NY BUY  IG only    paper close       nan  IG close   26908.4  drift_pause
  17:30 NY BUY  IG only    paper close       nan  IG close   26954.8  drift_pause
  17:35 NY BUY  IG only    paper close       nan  IG close   26969.5  drift_pause
  17:40 NY BUY  IG only    paper close       nan  IG close   26979.4  drift_pause
  17:45 NY BUY  IG only    paper close       nan  IG close   27014.7  drift_pause
  agreement: 0/6 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
8 Dec: ig_demo both 0 / paper-only 1 (10:55 NY SELL, runner live, paper -74.0 stop) / IG-only 5 (none taken); ig_live both 0 / paper-only 1 (same SELL) / IG-only 5 (all drift_pause). Live took nothing, so no live-vs-paper disagreement on a taken live trade.
9 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 9 (none taken); ig_live both 0 / paper-only 0 / IG-only 6 (all drift_pause). No live fills.

Note on ig_demo 9 Dec (demo only, no live money): trades.csv adds `2026-12-09T20:37:34 → 2026-12-10T00:01:43, side +1, paper_entry nan, IG 26437.6 → 26955.8, +518.2 pts, ig_limit` with no Ignition signal behind it (no 20:37 UTC BUY in signals.csv) — same cross-booking pattern as 7–8 Dec. Excluded from slippage (no signal close).

Running tally (from 2026-11-05, through 9 Dec): ig_demo agree 2/79, mean slippage -0.46 pts over 5 fills; ig_live agree 1/77 by script (2/78 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/156 by script (4/157 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-10 (NY day) — checked 2026-12-11 ~09:05 UTC
`data_nq_cache/nq_5m.csv` still ends 2026-12-09 21:10 UTC at ~08:50 UTC, again after waiting 10 min and pulling, and at 09:04 UTC. No "paper books" commit yet today (last: 10 Dec 08:45 UTC). 10 Dec cannot be compared; re-run `python src/ig_vs_paper.py 2026-12-10 ig_demo|ig_live` once the bars land.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-10 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-10 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
IG side from signals.csv (10 Dec NY day): ig_demo 4 signals: 22:05/22:30/22:35/22:50 UTC SELLs 25898.5–25953.7, all wide_spread; none taken. ig_live 4 signals: 22:05/22:30/22:35/22:40 UTC SELLs 25896.0–25951.8, all drift_pause; none taken. No new live fills (ig_live trades.csv has no 10–11 Dec rows). ig_live last_error.txt unchanged since 23 Nov (stale).

Note on ig_demo (demo only, no live money): last_error.txt was rewritten 11 Dec 07:25 UTC — `TypeError: 'NoneType' object is not subscriptable` at ig_runner.py:447 `check_closed_by_ig` (`self.pos["deal_id"]` with pos None). trades.csv adds rows with no Ignition signal behind them and paper_entry nan, all closed by `cap`: 10 Dec 02:00 UTC SELL -108.3, 10 Dec 18:04 UTC BUY 26134.6 → 25906.4 -228.2, 11 Dec 01:46 UTC SELL -40.1 — same cross-booking pattern as 7–9 Dec. Excluded from slippage (no signal close).

Running tally (from 2026-11-05, through 9 Dec — unchanged, 10 Dec not yet comparable): ig_demo agree 2/79, mean slippage -0.46 pts over 5 fills; ig_live agree 1/77 by script (2/78 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/156 by script (4/157 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-10 (completed), 2026-12-11 and 2026-12-14 (NY days) — checked 2026-12-15 ~09:05 UTC
`data_nq_cache/nq_5m.csv` ended 2026-12-13 23:55 UTC at 08:53 UTC; after waiting 10 min and pulling it ends 2026-12-14 23:55 UTC. 10 Dec (pending since 11 Dec) and 11 Dec (not yet logged) re-run now that their bars exist.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-10 New York
  17:05 NY SELL IG only    paper close       nan  IG close   25913.5  wide_spread
  17:30 NY SELL IG only    paper close       nan  IG close   25953.7  wide_spread
  17:35 NY SELL IG only    paper close       nan  IG close   25916.9  wide_spread
  17:50 NY SELL IG only    paper close       nan  IG close   25898.5  wide_spread
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 13:04 NY side +1: filled 26134.6 vs IG signal close nan -> +nan pts against us; result -228.2 pts (cap)
  IG fill 13:02 NY side +1: filled 26144.2 vs IG signal close nan -> +nan pts against us; result -97.5 pts (cap)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-10 New York
  17:05 NY SELL IG only    paper close       nan  IG close   25910.4  drift_pause
  17:30 NY SELL IG only    paper close       nan  IG close   25951.8  drift_pause
  17:35 NY SELL IG only    paper close       nan  IG close   25909.8  drift_pause
  17:40 NY SELL IG only    paper close       nan  IG close   25896.0  drift_pause
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-11 New York
  no Ignition signal on either feed — agree
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-11 New York
  no Ignition signal on either feed — agree
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-14 New York
  05:25 NY SELL IG only    paper close       nan  IG close   26242.6  ad_no_regime
  17:10 NY SELL IG only    paper close       nan  IG close   26049.7  wide_spread
  17:30 NY SELL IG only    paper close       nan  IG close   26032.6  wide_spread
  17:45 NY SELL IG only    paper close       nan  IG close   26026.2  wide_spread
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-14 New York
  17:10 NY SELL IG only    paper close       nan  IG close   26049.8  drift_pause
  17:30 NY SELL IG only    paper close       nan  IG close   26033.9  drift_pause
  17:45 NY SELL IG only    paper close       nan  IG close   26021.0  drift_pause
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
10 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 4 (none taken; the two 13:0x NY demo fills have no signal behind them — the cross-booking already noted, excluded from slippage); ig_live both 0 / paper-only 0 / IG-only 4 (all drift_pause).
11 Dec: no signal on any feed — agree.
14 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 4 (none taken); ig_live both 0 / paper-only 0 / IG-only 3 (all drift_pause). No new rows in either trades.csv for 11–15 Dec; no live fills. last_error.txt unchanged (ig_live 23 Nov, ig_demo 11 Dec).

Running tally (from 2026-11-05, through 14 Dec): ig_demo agree 2/87, mean slippage -0.46 pts over 5 fills; ig_live agree 1/84 by script (2/85 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/171 by script (4/172 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-15 (NY day) — checked 2026-12-16 ~09:20 UTC
`data_nq_cache/nq_5m.csv` ended 2026-12-14 23:55 UTC at 08:53 UTC; after waiting 10 min and pulling it ends 2026-12-15 23:55 UTC.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-15 New York
  17:20 NY SELL IG only    paper close       nan  IG close   25784.2  wide_spread
  18:15 NY SELL IG only    paper close       nan  IG close   25761.1  ad_tue_wed
  19:45 NY SELL IG only    paper close       nan  IG close   25652.6  ad_tue_wed
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-15 New York
  15:55 NY SELL IG only    paper close       nan  IG close   25721.7  drift_pause
  17:20 NY SELL IG only    paper close       nan  IG close   25786.6  drift_pause
  18:15 NY SELL IG only    paper close       nan  IG close   25763.1  drift_pause
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
15 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 3 (none taken); ig_live both 0 / paper-only 0 / IG-only 3 (all drift_pause). No new rows in either trades.csv (last: ig_demo 11 Dec, ig_live 27 Nov); no live fills. last_error.txt unchanged (ig_live 23 Nov, ig_demo 11 Dec).

Running tally (from 2026-11-05, through 15 Dec): ig_demo agree 2/90, mean slippage -0.46 pts over 5 fills; ig_live agree 1/87 by script (2/88 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/177 by script (4/178 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-16 (NY day) — checked 2026-12-17 ~09:05 UTC
`data_nq_cache/nq_5m.csv` ends 2026-12-15 23:55 UTC at 08:53 UTC and again at ~09:04 UTC (waited 10 min, pulled again). No "paper books 2026-12-17" commit yet (the 06:09 commit only touched paper15/16 summaries; yesterday's bars commit landed 08:58 UTC, so not yet overdue). 16 Dec cannot be compared; re-run `python src/ig_vs_paper.py 2026-12-16 ig_demo|ig_live` once the bars land.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-16 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-16 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
IG side from signals.csv (16 Dec NY day, 05:00 UTC 16 Dec – 05:00 UTC 17 Dec): ig_demo 7 BUY signals: 10:35 UTC 25966.8 (ad_tue_wed), 22:05/22:45/22:50 UTC 26285.5–26311.7 (wide_spread), 23:25/23:35 UTC 26336.1/26321.6 and 03:50 UTC 26484.6 (ad_tue_wed); none taken. ig_live 6 BUY signals: 22:05/22:25/22:45/22:50/23:40 UTC 26286.1–26325.6 and 03:50 UTC 26482.4, all drift_pause; none taken. No new rows in either trades.csv (last: ig_demo 11 Dec, ig_live 27 Nov); no live fills. last_error.txt unchanged in git (ig_live 23 Nov, ig_demo 11 Dec).

Running tally (from 2026-11-05, through 15 Dec — unchanged, 16 Dec not yet comparable): ig_demo agree 2/90, mean slippage -0.46 pts over 5 fills; ig_live agree 1/87 by script (2/88 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/177 by script (4/178 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-17 (NY day) — checked 2026-12-18 ~09:05 UTC
`data_nq_cache/nq_5m.csv` ends 2026-12-16 23:55 UTC at 08:53 UTC and again at ~09:04 UTC (waited 10 min, pulled again). No 18 Dec paper-bars commit yet (latest commits: ig daily 08:02/08:05 UTC). 17 Dec cannot be compared yet; re-run `python src/ig_vs_paper.py 2026-12-17 ig_demo|ig_live` once the bars land.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-17 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-17 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
IG side from signals.csv (17 Dec NY day, 05:00 UTC 17 Dec – 05:00 UTC 18 Dec): ig_demo 4 signals: 11:45 UTC BUY 26744.2 (ad_no_coil), 22:05 UTC BUY 27274.7 (wide_spread), 23:35 UTC SELL 27131.9 (ad_no_coil), 01:20 UTC (18 Dec) SELL 27139.7 **taken** — filled 27137.7 (slippage +2.0 pts, against us), closed 01:35 UTC at 27135.5 by ig_limit, +2.2 pts. ig_live 2 signals: 11:45 UTC BUY 26743.0 and 03:45 UTC (18 Dec) SELL 27158.1, both drift_pause; none taken. ig_live had no 01:20 UTC signal (demo-only; demo and live feeds differ). No new ig_live trades.csv rows (last 27 Nov); no live fills. last_error.txt unchanged in git (ig_live 23 Nov, ig_demo 11 Dec).

### 2026-12-16 (NY day) — re-run now the bars have landed
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-16 New York
  05:35 NY BUY  IG only    paper close       nan  IG close   25966.8  ad_tue_wed
  17:05 NY BUY  IG only    paper close       nan  IG close   26285.5  wide_spread
  17:45 NY BUY  IG only    paper close       nan  IG close   26303.5  wide_spread
  17:50 NY BUY  IG only    paper close       nan  IG close   26311.7  wide_spread
  18:25 NY BUY  IG only    paper close       nan  IG close   26336.1  ad_tue_wed
  18:35 NY BUY  IG only    paper close       nan  IG close   26321.6  ad_tue_wed
  22:50 NY BUY  IG only    paper close       nan  IG close   26484.6  ad_tue_wed
  agreement: 0/7 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-16 New York
  17:05 NY BUY  IG only    paper close       nan  IG close   26286.1  drift_pause
  17:25 NY BUY  IG only    paper close       nan  IG close   26317.3  drift_pause
  17:45 NY BUY  IG only    paper close       nan  IG close   26309.1  drift_pause
  17:50 NY BUY  IG only    paper close       nan  IG close   26317.3  drift_pause
  18:40 NY BUY  IG only    paper close       nan  IG close   26325.6  drift_pause
  22:50 NY BUY  IG only    paper close       nan  IG close   26482.4  drift_pause
  agreement: 0/6 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
16 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 7 (none taken); ig_live both 0 / paper-only 0 / IG-only 6 (all drift_pause).

Running tally (from 2026-11-05, through 16 Dec; 17 Dec pending paper bars): ig_demo agree 2/97, mean slippage -0.05 pts over 6 fills (includes the 17 Dec demo fill, +2.0; slippage is IG fill vs IG signal close so needs no paper bars); ig_live agree 1/93 by script (2/94 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/190 by script (4/191 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-18 (NY day) — checked 2026-12-19 ~09:20 UTC
`data_nq_cache/nq_5m.csv` ended 2026-12-17 23:55 UTC at 08:53 UTC; after a 10-min wait the 09:02 UTC "paper books 2026-12-19" commit brought it to 2026-12-18 21:10 UTC.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-18 New York
  00:20 NY SELL IG only    paper close       nan  IG close   27122.8  ad_no_regime
  02:25 NY SELL IG only    paper close       nan  IG close   27170.0  ad_no_coil
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-18 New York
  no Ignition signal on either feed — agree
```
18 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 2 (none taken); ig_live no signal on either feed. No new trades.csv rows (ig_demo last = 18 Dec 01:20 UTC fill, already logged under 17 Dec; ig_live last 27 Nov); no live fills. last_error.txt unchanged in git (ig_live 23 Nov, ig_demo 11 Dec).

### 2026-12-17 (NY day) — re-run now the bars have landed
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-17 New York
  06:45 NY BUY  IG only    paper close       nan  IG close   26744.2  ad_no_coil
  17:05 NY BUY  IG only    paper close       nan  IG close   27274.7  wide_spread
  18:35 NY SELL IG only    paper close       nan  IG close   27131.9  ad_no_coil
  20:20 NY SELL IG only    paper close       nan  IG close   27139.7  taken
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 20:20 NY side -1: filled 27137.7 vs IG signal close 27139.7 -> +2.0 pts against us; result +2.2 pts (ig_limit)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-17 New York
  06:45 NY BUY  IG only    paper close       nan  IG close   26743.0  drift_pause
  22:45 NY SELL IG only    paper close       nan  IG close   27158.1  drift_pause
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
17 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 4 (1 taken on demo, paper had no signal); ig_live both 0 / paper-only 0 / IG-only 2 (both drift_pause).

Running tally (from 2026-11-05, through 18 Dec): ig_demo agree 2/103, mean slippage -0.05 pts over 6 fills; ig_live agree 1/95 by script (2/96 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/198 by script (4/199 adjusted) — below 50% past the 10-signal mark (unchanged condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-21 (NY day) — checked 2026-12-22 ~09:10 UTC
`data_nq_cache/nq_5m.csv` ended 2026-12-20 23:55 UTC at 08:53 UTC and still did at ~09:08 UTC after the 10-min wait and second pull (no "paper books 2026-12-22" commit yet).
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-21 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-21 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
21 Dec: comparison pending paper bars (re-run on the next check). No new trades.csv rows (ig_demo last = 18 Dec 01:20 UTC fill; ig_live last 27 Nov), so no new fills and no slippage change. ig_demo/last_error.txt updated in git 2026-12-21 09:54 UTC: trading_ig create_session traceback at runner start (session login failed). The demo runner has pushed normally since (latest commit 2026-12-22 08:53 UTC). ig_live/last_error.txt unchanged (23 Nov).

Running tally (from 2026-11-05, through 18 Dec; 21 Dec pending paper bars): ig_demo agree 2/103, mean slippage -0.05 pts over 6 fills; ig_live agree 1/95 by script (2/96 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/198 by script (4/199 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-22 (NY day) — checked 2026-12-23 ~09:10 UTC; also re-ran 2026-12-21 now its bars have landed
`data_nq_cache/nq_5m.csv` ended 2026-12-21 23:55 UTC at 08:53 UTC and still did at ~09:08 UTC after the 10-min wait and second pull.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-21 New York
  18:00 NY BUY  IG only    paper close       nan  IG close   27926.7  ad_no_coil
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-21 New York
  no Ignition signal on either feed — agree
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-22 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-22 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
21 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 1 (ad_no_coil, not taken); ig_live no signal on either feed.
22 Dec: comparison pending paper bars (re-run on the next check). No new trades.csv rows (ig_demo last = 18 Dec 01:20 UTC fill; ig_live last 27 Nov), so no new fills and no slippage change. last_error.txt unchanged (demo 21 Dec, live 23 Nov).

Running tally (from 2026-11-05, through 21 Dec; 22 Dec pending paper bars): ig_demo agree 2/104, mean slippage -0.05 pts over 6 fills; ig_live agree 1/95 by script (2/96 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/199 by script (4/200 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-23 (NY day) — checked 2026-12-24 ~09:05 UTC; also re-ran 2026-12-22 now its bars have landed
`data_nq_cache/nq_5m.csv` ended 2026-12-22 21:10 UTC at 08:53 UTC and still did at ~09:05 UTC after the 10-min wait and second pull.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-22 New York
  03:55 NY SELL IG only    paper close       nan  IG close   27601.0  ad_tue_wed
  07:45 NY SELL IG only    paper close       nan  IG close   27492.5  ad_tue_wed
  17:15 NY BUY  IG only    paper close       nan  IG close   27573.7  wide_spread
  17:35 NY BUY  IG only    paper close       nan  IG close   27573.6  wide_spread
  17:40 NY BUY  IG only    paper close       nan  IG close   27578.3  wide_spread
  17:50 NY BUY  IG only    paper close       nan  IG close   27587.9  wide_spread
  18:05 NY BUY  IG only    paper close       nan  IG close   27620.3  ad_tue_wed
  19:25 NY BUY  IG only    paper close       nan  IG close   27578.6  ad_tue_wed
  agreement: 0/8 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-22 New York
  17:35 NY BUY  IG only    paper close       nan  IG close   27571.5  drift_pause
  17:40 NY BUY  IG only    paper close       nan  IG close   27576.9  drift_pause
  17:50 NY BUY  IG only    paper close       nan  IG close   27586.7  drift_pause
  18:05 NY BUY  IG only    paper close       nan  IG close   27620.8  drift_pause
  agreement: 0/4 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-23 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-23 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
22 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 8 (none taken); ig_live both 0 / paper-only 0 / IG-only 4 (all drift_pause).
23 Dec: comparison pending paper bars (re-run on the next check). No new trades.csv rows (ig_demo last = 18 Dec 01:20 UTC fill; ig_live last 27 Nov), so no new fills and no slippage change. last_error.txt unchanged (demo 21 Dec, live 23 Nov).

Running tally (from 2026-11-05, through 22 Dec; 23 Dec pending paper bars): ig_demo agree 2/112, mean slippage -0.05 pts over 6 fills; ig_live agree 1/99 by script (2/100 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/211 by script (4/212 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-24 (NY day) — checked 2026-12-25 ~09:05 UTC; also re-ran 2026-12-23 now its bars have landed
`data_nq_cache/nq_5m.csv` ended 2026-12-23 23:55 UTC at 08:53 UTC and still did at ~09:05 UTC after the 10-min wait and second pull (24 Dec was a half-day / Christmas Eve).
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-23 New York
  17:00 NY BUY  IG only    paper close       nan  IG close   27928.7  wide_spread
  17:10 NY BUY  IG only    paper close       nan  IG close   27933.3  wide_spread
  17:20 NY BUY  IG only    paper close       nan  IG close   27934.5  wide_spread
  17:25 NY BUY  IG only    paper close       nan  IG close   27949.5  wide_spread
  17:55 NY BUY  IG only    paper close       nan  IG close   27937.4  wide_spread
  18:40 NY BUY  IG only    paper close       nan  IG close   27917.8  ad_tue_wed
  20:25 NY SELL IG only    paper close       nan  IG close   27826.0  ad_tue_wed
  agreement: 0/7 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-23 New York
  17:00 NY BUY  IG only    paper close       nan  IG close   27927.6  drift_pause
  17:10 NY BUY  IG only    paper close       nan  IG close   27928.7  drift_pause
  17:20 NY BUY  IG only    paper close       nan  IG close   27932.7  drift_pause
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-24 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-24 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
23 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 7 (none taken); ig_live both 0 / paper-only 0 / IG-only 3 (all drift_pause).
24 Dec: comparison pending paper bars (re-run on the next check). No new trades.csv rows (ig_demo last = 18 Dec 01:20 UTC fill; ig_live last 27 Nov), so no new fills and no slippage change. last_error.txt unchanged (demo 21 Dec, live 23 Nov).

Running tally (from 2026-11-05, through 23 Dec; 24 Dec pending paper bars): ig_demo agree 2/119, mean slippage -0.05 pts over 6 fills; ig_live agree 1/102 by script (2/103 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/221 by script (4/222 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-24 (NY day, half-day) — checked 2026-12-26 ~08:55 UTC
`data_nq_cache/nq_5m.csv` ends 2026-12-24 18:10 UTC (Christmas Eve early close), so the 24 Dec comparison could run.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-24 New York
  13:15 NY SELL IG only    paper close       nan  IG close   27970.6  wide_spread
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-24 New York
  13:15 NY SELL IG only    paper close       nan  IG close   27970.6  drift_pause
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
24 Dec: paper no signal. ig_demo both 0 / paper-only 0 / IG-only 1 (not taken, wide_spread); ig_live both 0 / paper-only 0 / IG-only 1 (not taken, drift_pause).
No new trades.csv rows (ig_demo last = 18 Dec 01:20 UTC fill; ig_live last 27 Nov), so no new fills and no slippage change. ig_demo last_error.txt updated 25 Dec 17:24 UTC (trading_ig ApiExceededException at session creation, Christmas Day, demo runner only); ig_live last_error unchanged (23 Nov). ig_vs_paper.py itself ran without error.

Running tally (from 2026-11-05, through 24 Dec): ig_demo agree 2/120, mean slippage -0.05 pts over 6 fills; ig_live agree 1/103 by script (2/104 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/223 by script (4/224 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-28 (NY day) — checked 2026-12-29 ~09:10 UTC
`data_nq_cache/nq_5m.csv` still ends 2026-12-24 18:10 UTC (last updated by the 25 Dec paper run; today's 08:35 UTC paper-books push did not add NQ bars). Waited 10 minutes and pulled again: unchanged. So the 28 Dec comparison could not run.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
28 Dec: comparison pending paper bars (re-run on the next check). ig_demo signals.csv has 4 IG signals on 28 Dec UTC (06:50 SELL taken; 10:30 SELL ad_no_regime; 22:35 BUY wide_spread; 23:15 BUY ad_no_coil).
New ig_demo trades.csv row: signal 2026-12-28 06:50 UTC SELL, signal close 27786.30, IG fill 27784.90, exit 27686.10 ig_limit, +98.80 pts. Fill slippage 1.4 pts against us (demo, not live). ig_live: no new trades (last 27 Nov). ig_demo last_error.txt updated 28 Dec 04:07 UTC (IG 403 "request denied for security purposes" at session creation, demo runner only); ig_live last_error unchanged (23 Nov). ig_vs_paper.py itself ran without error.

Running tally (from 2026-11-05, through 24 Dec; 28 Dec pending paper bars): ig_demo agree 2/120, mean slippage +0.16 pts over 7 fills; ig_live agree 1/103 by script (2/104 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/223 by script (4/224 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-29 (NY day) — checked 2026-12-30 ~09:10 UTC
`data_nq_cache/nq_5m.csv` still ends 2026-12-24 18:10 UTC. Today's 08:36 UTC paper-books push did not add NQ bars (third run in a row: 25 Dec was the last NQ update). Waited 10 minutes and pulled again: unchanged. So neither 28 Dec nor 29 Dec could be compared.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-29 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-29 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
28 and 29 Dec: comparison pending paper bars (re-run on the next check).
29 Dec UTC IG signals, none taken: ig_demo 8 (00:30 BUY cooloff; 21:40, 23:05, 23:10 SELL ad_tue_wed; 22:00, 22:40, 22:45, 22:50 SELL wide_spread); ig_live 5 (11:45, 17:05, 22:00, 22:40, 22:50 SELL, all drift_pause).
No new trades.csv rows (ig_demo last = 28 Dec 06:50 UTC signal, already logged; ig_live last 27 Nov), so no new fills and no slippage change. last_error.txt unchanged in git for both runners (ig_demo 28 Dec 04:07 UTC, ig_live 23 Nov). ig_vs_paper.py itself ran without error.

Running tally (from 2026-11-05, through 24 Dec; 28–29 Dec pending paper bars): ig_demo agree 2/120, mean slippage +0.16 pts over 7 fills; ig_live agree 1/103 by script (2/104 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/223 by script (4/224 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-30 (NY day) — checked 2026-12-31 ~09:05 UTC
`data_nq_cache/nq_5m.csv` still ends 2026-12-24 18:10 UTC (last changed in the 25 Dec paper run). No 31 Dec main paper-books push yet at check time; the 28 and 30 Dec main runs logged books 7/8/13 (incl. Ignition) as skipped or pending with "Dukascopy unreachable". Waited 10 minutes and pulled again: unchanged. So 28, 29 and 30 Dec could not be compared.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-29 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-29 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-30 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-30 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
28–30 Dec: comparison pending paper bars (re-run on the next check).
30 Dec UTC IG signals, none taken: ig_demo 2 (22:15 SELL wide_spread; 23:40 SELL ad_tue_wed); ig_live 3 (11:30 BUY, 22:15 SELL, 22:25 SELL, all drift_pause).
No new trades.csv rows (ig_demo last = 28 Dec 06:50 UTC signal, already logged; ig_live last 27 Nov), so no new fills and no slippage change. last_error.txt unchanged in git for both runners (ig_demo 28 Dec 04:07 UTC, ig_live 23 Nov). ig_vs_paper.py itself ran without error.

Running tally (from 2026-11-05, through 24 Dec; 28–30 Dec pending paper bars): ig_demo agree 2/120, mean slippage +0.16 pts over 7 fills; ig_live agree 1/103 by script (2/104 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/223 by script (4/224 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-31 (NY day) — checked 2027-01-01 ~09:10 UTC
`data_nq_cache/nq_5m.csv` still ends 2026-12-24 18:10 UTC (last changed in the 25 Dec paper run). No 1 Jan main paper-books push at check time (the 31 Dec 09:11 UTC main run added crypto 15m bars but no NQ bars). Waited 10 minutes and pulled again: unchanged. So 28, 29, 30 and 31 Dec could not be compared — four NY trading days now pending.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-28 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-29 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-29 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-30 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-30 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-31 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-31 New York
  paper feed has no bars for this day yet — run after the 07:23 paper update
```
28–31 Dec: comparison pending paper bars (re-run on the next check).
31 Dec UTC IG signals: ig_demo 5, all SELL (06:20 and 10:05 marked "taken" in signals.csv, but last_run.log shows both "skipped — book exposure already at the 5x cap", so no order; 08:30 ad_no_coil; 11:15 and 12:45 ad_no_regime); ig_live 1 (12:45 SELL drift_pause).
No new trades.csv rows (ig_demo last = 28 Dec 06:50 UTC signal, already logged; ig_live last 27 Nov), so no new fills and no slippage change. last_error.txt unchanged in git for both runners (ig_demo 28 Dec 04:07 UTC, ig_live 23 Nov). ig_vs_paper.py itself ran without error. Note: ig_demo logs show IG historical-data allowance exceeded on every market (runner falls back to cache + own logged bars; input checks pass).

Running tally (from 2026-11-05, through 24 Dec; 28–31 Dec pending paper bars): ig_demo agree 2/120, mean slippage +0.16 pts over 7 fills; ig_live agree 1/103 by script (2/104 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/223 by script (4/224 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)

## 2026-12-31 (NY day), plus pending 28–30 Dec — checked 2027-01-02 ~09:00 UTC
`data_nq_cache/nq_5m.csv` now ends 2026-12-31 21:10 UTC (1 Jan 10:20 UTC paper-books push), so the four pending days were run. 1 Jan was a US market holiday, so 31 Dec is the previous NY trading day.
```
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-28 New York
  01:50 NY SELL IG only    paper close       nan  IG close   27786.3  taken
  05:30 NY SELL IG only    paper close       nan  IG close   27705.5  ad_no_regime
  17:35 NY BUY  IG only    paper close       nan  IG close   27934.2  wide_spread
  18:15 NY BUY  IG only    paper close       nan  IG close   27940.8  ad_no_coil
  19:30 NY BUY  IG only    paper close       nan  IG close   27937.3  cooloff
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
  IG fill 01:50 NY side -1: filled 27784.9 vs IG signal close 27786.3 -> +1.4 pts against us; result +98.8 pts (ig_limit)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-28 New York
  05:30 NY SELL IG only    paper close       nan  IG close   27707.6  drift_pause
  17:35 NY BUY  IG only    paper close       nan  IG close   27933.4  drift_pause
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-29 New York
  16:40 NY SELL IG only    paper close       nan  IG close   27743.0  ad_tue_wed
  17:00 NY SELL IG only    paper close       nan  IG close   27734.9  wide_spread
  17:40 NY SELL IG only    paper close       nan  IG close   27724.3  wide_spread
  17:45 NY SELL IG only    paper close       nan  IG close   27720.9  wide_spread
  17:50 NY SELL IG only    paper close       nan  IG close   27716.0  wide_spread
  18:05 NY SELL IG only    paper close       nan  IG close   27723.7  ad_tue_wed
  18:10 NY SELL IG only    paper close       nan  IG close   27716.9  ad_tue_wed
  agreement: 0/7 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-29 New York
  06:45 NY SELL IG only    paper close       nan  IG close   27827.4  drift_pause
  12:05 NY SELL IG only    paper close       nan  IG close   27799.1  drift_pause
  17:00 NY SELL IG only    paper close       nan  IG close   27734.9  drift_pause
  17:40 NY SELL IG only    paper close       nan  IG close   27724.8  drift_pause
  17:50 NY SELL IG only    paper close       nan  IG close   27715.9  drift_pause
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-30 New York
  17:15 NY SELL IG only    paper close       nan  IG close   27549.3  wide_spread
  18:40 NY SELL IG only    paper close       nan  IG close   27532.2  ad_tue_wed
  agreement: 0/2 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-30 New York
  06:30 NY BUY  IG only    paper close       nan  IG close   27852.6  drift_pause
  17:15 NY SELL IG only    paper close       nan  IG close   27550.2  drift_pause
  17:25 NY SELL IG only    paper close       nan  IG close   27555.1  drift_pause
  agreement: 0/3 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_demo), 2026-12-31 New York
  01:20 NY SELL IG only    paper close       nan  IG close   27509.7  taken
  03:30 NY SELL IG only    paper close       nan  IG close   27449.1  ad_no_coil
  05:05 NY SELL IG only    paper close       nan  IG close   27463.7  taken
  06:15 NY SELL IG only    paper close       nan  IG close   27458.7  ad_no_regime
  07:45 NY SELL IG only    paper close       nan  IG close   27358.6  ad_no_regime
  agreement: 0/5 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
IGNITION v1.1 — paper feed vs IG (ig_live), 2026-12-31 New York
  07:45 NY SELL IG only    paper close       nan  IG close   27361.9  drift_pause
  agreement: 0/1 signals on both feeds while the IG runner was live (0 paper signals fell outside its sessions)
```
28–31 Dec: paper feed produced no signals on any of the four days; IG produced 30 (ig_demo 19, ig_live 11), all "IG only". Paper only while the runner was live: 0. The only fill is the 28 Dec 06:50 UTC ig_demo SELL (+1.4 pts against us, +98.8 pts result), already logged and counted on 29 Dec. The 31 Dec ig_demo "taken" signals (06:20, 10:05 UTC) placed no order (5x book-exposure cap), so there are no new trades.csv rows. ig_live took nothing (all drift_pause), last live fill 27 Nov. last_error.txt unchanged in git (ig_demo 28 Dec 04:07 UTC, ig_live 23 Nov). ig_vs_paper.py ran without error.

Running tally (from 2026-11-05, through 31 Dec): ig_demo agree 2/139, mean slippage +0.16 pts over 7 fills; ig_live agree 1/114 by script (2/115 adjusted), mean slippage +1.86 pts over 8 fills. Combined 3/253 by script (4/254 adjusted). Still below 50% past the 10-signal mark (same condition, already reported). No live fills since 27 Nov. (Sign convention: positive slippage = against us.)
