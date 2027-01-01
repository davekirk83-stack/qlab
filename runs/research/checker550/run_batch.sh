#!/bin/bash
# each line: name  C550_TH (or -)  C550_SRC (or -) ; today-equivalent setting of checker 529 (hi spread, fed funds + 2.5% financing, minimum lot scaled, pot reset 395 each January), gamma rule as live (G537=LIVE)
cd /home/claude/qlab
B=/home/claude/qlab/runs/research/checker550
run1() { set -- $1; th=${2/-/}; src=${3/-/}; [ -n "$src" ] && export C550_SRC=$src; C550_TH=$th C529_SPREAD=hi C529_FIN=ff C529_INTRA=0 C529_MINSCALE=1 C529_RESET=395 G537=${G:-LIVE} python3 -B $B/replay550.py 1 2010-01-01 2026-12-31 $B/out/$1${SUF}.json /home/claude/qlab/config/live_pot.json 395 > $B/out/$1${SUF}.log 2>&1; echo "$1${SUF} done $(tail -1 $B/out/$1${SUF}.log)" >> $B/out/batch.log; }
export -f run1; export B
grep -v '^#' $1 | xargs -P 2 -I{} bash -c 'run1 "{}"'
echo "BATCH $1 FINISHED" >> $B/out/batch.log
