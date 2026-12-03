# 314 — Early-session order-flow day book, QQQ (3 Dec 2026, 17:20)

DK 17:20: "Yes, create something." Script src/research/flow_day_book.py (rules and pass marks committed before the run).

**Idea:** first 30 min (09:30–10:00 ET) buy/sell imbalance from true flow, taken only when it agrees with the first-30-min price move; enter 10:00 with it (CONT) or against it (FADE); exit 15:55. Cost 1.3bp (stress 2.5). Six configs chosen on train 2016–21 only; verdict on 2022–Nov 2026.

| | Train 2016–21 | Test 2022–26 |
|---|---|---|
| FADE (any size) | −6.2 bp, t −2.2 | −9.1 bp, t −2.2 |
| CONT, all days | +3.6 bp, t 1.3 | +6.5 bp, t 1.6 |
| **CONT, top half by imbalance (train pick)** | +4.5 bp, t 1.3 | **+4.0 bp, t 0.65**, by year 2022 +10, 2023 −8, 2024 +15, 2025 +11, 2026 −5 |

**FAIL** (needed t >= 2, >= 3 of 5 years, stress positive; got t 0.65, 3 of 5, stress +2.8).
Reading: fading the opening move reliably loses (t −2.2 both periods), so early flow does carry through the day, but continuation is small (~+4–6 bp gross-of-nothing, ~half a basis point of Sharpe-grade signal) and not significant; the larger-imbalance filter did not help. Not built. Closed.
