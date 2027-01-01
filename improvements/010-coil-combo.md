# 010-012 Coil: later entry + volume gate together (1 Jan 2027, doc 547)

Run again:  python3 -B src/research/coil_combo.py     Rules fixed first: runs/research/coil_combo/RULES.md. Trades of every version: runs/research/coil_combo/trades_*.csv.
Window 1 Apr - 20 Nov 2026 (true CME volume), costs 1.2 / 2.2 points, exit unchanged (stop 50, trail arms +47, trails 27.5).

version     trades  per trade  won   total   first half / second half   worst stretch
NOW           758    +1.34     55%   +1,019      +256 /   +763              -916      (the live rule)
D10           746    +3.08     56%   +2,300      +927 / +1,373              -952
H30           531    +4.85     57%   +2,577      +895 / +1,682              -696      <- demo version
H20           436    +3.98     57%   +1,734      +495 / +1,239              -786
D20           743    +1.34     54%     +998      +182 /   +816            -1,195
H30/20        404    +2.37     55%     +959      +566 /   +392              -876
NOW+G         668    +1.68     53%   +1,123      +853 /   +270            -1,077
D10+G         646    +0.82     52%     +532      +702 /   -170            -1,274
H30+G         411    +2.03     54%     +833      +300 /   +533              -720
H20+G         324    +3.77     56%   +1,223      +344 /   +878              -797
D20+G         634    -0.16     51%     -104      +335 /   -440              -923
H30/20+G      316    +2.62     55%     +828      +237 /   +591              -622

H30 = wait 10 minutes after the signal bar; deal at market only if price never traded 30 points against the signal close and is not more than 25 beyond it.
Same version on 2024 - Nov 2026 (register 002, "H 30/10" in runs/research/coil_entry/hold.txt): 2,318 trades, +2.30 a trade against +0.91, total +5,334 against +2,710,
11 of 12 quarters up.
Demo engine: src/ig_coil_engine.py, flag IG_COIL_ENTRY=hold10 (demo workflow only), every-signal log runs/ig_demo/coil_hold_log.csv.
