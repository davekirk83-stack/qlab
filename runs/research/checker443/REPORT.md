# Checker 443: spin-off drift (A) and new-listing fade/lock-up short (B)
Own code: runs/research/checker443/chk.py (written before reading the scripts). Outputs: A_E1_12.csv, B_fade.csv.
Net/abnormal in fractions of 1 = x100 for %. TEST for A = entry years 2017-2025. Hold windows ending after Dec 2026 are dropped (none counted).

## TEST A (spin-off drift), 151 events found (matches the script's 151)
E1 12m (n excludes events with no benchmark, i.e. entries before 2011 need >24m seasoned stocks):
| set | n | mean net | median net | mean abn | median abn | hit | yr-clustered t | worst yr |
|---|---|---|---|---|---|---|---|---|
| ALL | 86 | +36.9% | +12.7% | +26.4% | +7.6% | 53% | 1.82 | -41.1% (2018) |
| TRAIN 09-16 | 37 | +20.3% | +16.6% | +10.0% | +11.9% | 57% | 1.81 | -19.7% (2014) |
| TEST 17-25 | 49 | +49.4% | +12.4% | +38.7% | +2.3% | 51% | 1.39 | -41.1% (2018) |
Robustness (E1 12m abnormal): ALL ex-top-3 = +6.1% (median +4.7%); 1/99 winsorised = +17.3%. TRAIN ex-top-3 +2.1%, winsor +9.8%. TEST ex-top-3 +3.0%, winsor +29.9% (median ex-top-3 -4.7%).
Top 5: SNDK (Sandisk, entry Feb-2025, +1230%), BHVN (Biohaven new, 2022-09, +308%), GRAL (GRAIL, 2024-06, +223%), VAC (2011-11, +132%), PNTG (2019-10, +129%). Bottom 5: CVEO -92%, SER (Serina Therapeutics, 2018-11, -86%), ENVA -68%, SPHR -66%, REZI -66%.
Data check: SNDK +1230% is a real move (post-WDC spin Feb 2025 ~$36 to >$400 by 2026). No adjusted-price glitch in the top 5. But SER (Serina) is a biotech reverse merger / shell, not a real spin-off (Form 10 filer) and BHVN (Biohaven Ltd) is a spin-off of a biotech from Biohaven Pharma in 2022: real spin, but speculative. SER's entry (2018-11) could be a ticker/identity artefact; not verified. Whole TEST mean is carried by 3 events (SNDK, BHVN, GRAL): with them removed the TEST mean is +3% and median is negative. By entry year, 2025 (+252%, n=5) and 2022 (+120%) dominate.
| horizon | E1 n | E1 mean abn (ALL / TRAIN / TEST) | E1 med abn ALL | E1 hit | E2 n | E2 mean abn (ALL / TRAIN / TEST) |
|---|---|---|---|---|---|---|
| 3m | 88 | +2.5% / +5.7% / +0.1% | -3.6% | 47% | 127 | +1.6% / +2.3% / +1.1% |
| 6m | 88 | +5.1% / +5.7% / +4.6% | -1.9% | 47% | 127 | +8.6% / +5.7% / +10.6% |
| 12m | 86 | +26.4% / +10.0% / +38.7% | +7.6% | 53% | 124 | +22.8% / +10.4% / +31.2% |
t (year-clustered): E1 3m 0.62, 6m 1.23, 12m 1.82; E2 3m 1.13, 6m 2.56, 12m 1.65. E2 12m TEST median abn -3.8%.
CONTROL (new listings, non-Form-10, E1 12m, same floors/benchmark): n=1261, mean abn -16.2% (-18.0% if the benchmark also excludes new listings), median -28.8%, hit 30%, t_yr -1.75. 6m ~ -14.7%, 3m ~ -6%.

## TEST B (new-listing fade / lock-up short). 2,919 new-listing events (matches script). Positive = short profit, after 1.5% + 4%/yr
| window | set | n | mean | median | hit | month-cluster t (event-weighted) | worst | 5th pct |
|---|---|---|---|---|---|---|---|---|
| A lock-up L+5->7 | TRAIN | 214 | -0.4% | -1.7% | 40% | -0.32 | -93% | -29% |
| | TEST | 578 | +2.2% | +2.6% | 55% | 1.61 | -140% (RYM) | -39% |
| | ALL | 922 | +1.6% | +1.5% | 51% | 1.47 | | |
| P L+2->4 | TRAIN/TEST/ALL | 244/606/973 | +0.4/+3.8/+3.6% | 0.5/5.9/4.7% | 45/63/58% | 0.26/1.63/2.23 | -593% (QS) | -44% |
| P L+8->10 | TRAIN/TEST/ALL | 228/597/963 | -0.7/-0.5/-0.6% | | 40/54/50% | -0.65/-0.23/-0.45 | -381% (GMEX) | |
| P L+10->12 | TRAIN/TEST/ALL | 230/595/977 | -3.9/+2.6/+1.0% | | 39/55/51% | -3.26/1.54/0.84 | -109% | |
| B fade L+1->13 | TRAIN | 268 | -1.2% | -1.8% | 41% | -0.51 | -222% | -69% |
| | TEST 17-24 | 648 | +15.3% | +32.4% | 71% | 3.08 | -945% (AMR) | -118% |
| | ALL | 1023 | +14.5% | +25.3% | 65% | 4.19 | | -92% |
Lock-up window A (L+5->7) is NOT distinguishable from its placebos: TEST +2.2% vs placebos +3.8%, -0.5%, +2.6%. No lock-up effect.

B fade in TEST: it is a bubble result. By entry year mean/median: 2017 -15/+2, 2018 +5/+11, 2019 -38/-7, 2020 +22/+41, 2021 +41/+53, 2022 +39/+42, 2023 -6/-8, 2024 -15/-3. Entries 2020-22 (n=381, 59% of TEST events) mean +35.7% median +51.6%; entries outside 2020-22 (n=267) mean -13.9%, median +1.2%. TRAIN (2009-16) is -1.2%. Year-clustered t of TEST = 0.42; mean of per-year means = +4.1%; 12-month-block clustered t = 1.34; equal-weighted mean of month means = +3.3% (t 0.70). The event-weighted t (3.08/4.19) is inflated because 2021 has 37% of events. Overlapping 12-month windows are also not independent. Tail: 6.2% of TEST events lost more than 100% (stock more than doubled); excluding them the mean is +30%, so the mean is not outlier driven in the sense of 1-2 names (ex worst 5 +19.6%, winsor 1/99 +17.3%) but the sign is entirely a 2020-22 de-SPAC/IPO-crash effect (stocks that peaked in 2020-21 fell in 2021-22).

Extremes: -945% AMR (entry 2021-03, raw $12.6 -> $132 by Mar-2022): the price is real (coal rally, adj vs raw consistent, no split), BUT AMR is Contura Energy renamed to Alpha Metallurgical Resources, not a new listing; the panel's first price is Feb-2021 only because of ticker history. So it is a data/identity fault in event definition. GOTU (-593% in B, entry 2019-07) is a real IPO and real surge (GSX Techedu, +588%). QS -593% (placebo L+2->4, Oct-Dec 2020: $11.8 -> $84, de-SPAC with prior history under the ticker) real price move. GMEX -381% (L+8->10) is a DATA FAULT: raw price ~1.4-37 million dollars, dollar volume zero in most months, passes the $2/$2m floor in one month. Other worst B names (ASAN, PTON, FSLY, NBIS, ZIM, FVRR, BEAM, LCID) show no split/glitch (adj/raw ratio constant or normal dividend drift); ZIM raw/adj changes through dividends only. These are real rises while short. They would be real losses for a short, but a short stop-out/margin call would have occurred before such moves; the mean does not model that, and borrow on IPO stocks is unavailable or far above 4%/yr.

## Where a flawed implementation would differ (and what the script does)
- Look-ahead: floors, seasoning and the benchmark must be taken at the entry month, not the listing month; with entry = L+1..L+5 this matters for L+5 floors (stocks that crashed fail the $2 floor at entry L+5 only if checked at entry; checking at L would keep them in). The script checks at entry. OK.
- Benchmark including events: Form 10 spinoffs and new listings are excluded in both; including new listings lowers the benchmark by ~2 points for the control (-16.2 vs -18.0).
- Survivorship: only currently listed names; delisted/bankrupt/acquired events are missing. This flatters long A (spin-offs that later failed are missing; REZI-type losers who survive are in) and flatters the control less. For B (short) survivorship biases against the short, since dead new listings (the best short winners, e.g. fades to zero and SPAC failures) are absent, so the real B effect could be better for the short outside bubble, but a short also faces forced buy-ins. Net effect uncertain; an index of 5,193 survivors vs perhaps 8,000+ listings 2009-2026 could shift B/A by several points a year.
- Event n: script's n counts events from 2009-2010 whose benchmark is NaN (seasoning >24m not satisfiable until 2011): 88/90 shown vs my 86/88 with a benchmark; means unaffected.
- Hold windows past Dec 2026: none counted (t+h < N). Last entries (Dec-2025 + 12m = Dec-2026) are the latest allowed; B TEST stops at entry year 2024 by construction.
- Off-by-one: first-priced month equals listing month (first month-end close, may be a partial month or a month after the real listing); E1 entry = that close, so first-month partial-month IPO pop is excluded. Month index = positional, correct as long as there are no gaps in the monthly panel (none found).

## Comparison with the scripts (src/research/spinoff_443.py, lockup_443b.py)
Means, medians, hit rates agree to 0.1 point on every row (e.g. E1 12m ALL abn +26.4%, TEST +38.7%, control -16.2%; B fade TEST +15.27%, worst -945%, p5 -118%). Differences: (1) script n includes 2 events (ASPS 2009, BWXT 2010) with NaN benchmark: n 88 vs 86, 39 vs 37, 90 vs 88, and its year-t is computed on slightly different year sets (E1 12m ALL 1.94 vs 1.82; TRAIN 2.09 vs 1.81 - probably the NaN-mean year handling or my per-year grouping; conclusion unchanged). (2) B t: script reports the t of the equal-weighted mean of monthly means (ALL 1.21, TEST 0.70); my event-weighted month-cluster t is 4.19 / 3.08. The script's is the more conservative and the better one; neither accounts for the 12-month overlap. (3) Benchmark exclusions match mine (A: Form-10 set; B: Form-10 plus new listings).
Conclusion: no coding error found in either script; replication is exact.

## Verdict
- A, spin-off drift: NOT reliable. E1 12m abn +26% / +39% TEST is carried by 3 events (SNDK, BHVN, GRAL); ex-top-3 mean is +6% ALL, +3% TEST, with medians +7.6% ALL and +2.3% TEST, and E1 TEST median negative at 3m/6m; t about 1.4-1.8 only. 3m and 6m E1 not significant; E2 6m has t 2.6 but small size. TRAIN +10% at t 1.8 weak. Survivorship flatters it. At best a weak, fat-tailed lottery; not a tradeable edge claim.
- Control new listings -16%: real, consistent with known IPO underperformance, but is survivorship-conservative (dead names missing) and includes ticker renames/de-SPAC history artefacts.
- B lock-up L+5->7: no effect (placebos equal). B fade L+1->13: the positive TEST (+15%, +32% median) is a 2020-22 bubble-unwind effect (outside those entry years -14%, TRAIN -1%), year-clustered t 0.4. Not reliable as a standing strategy; additionally untradeable (borrow, margin on +500-900% squeezes). The -945% AMR is a real price but a mislabelled event (rename), -593% QS real de-SPAC; GMEX -381% in a placebo is a data fault.
