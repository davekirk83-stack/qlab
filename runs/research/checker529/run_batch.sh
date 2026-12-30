#!/bin/bash
# usage: run_batch.sh <jobs file>; each line: SPREAD FIN INTRA from to outname cfgtag startpot
cd /home/claude/qlab
B=/home/claude/qlab/runs/research/checker529
run1() { set -- $1; C529_SPREAD=${1/-/} C529_FIN=${2/-/} C529_INTRA=$3 python3 $B/replay529.py 1 $4 $5 $B/out/$6.json $B/proposal/live_pot_$7.json $8 > $B/out/$6.log 2>&1; echo "$6 done $(tail -1 $B/out/$6.log)" >> $B/out/batch.log; }
export -f run1; export B
grep -v '^#' $1 | xargs -P 2 -I{} bash -c 'run1 "{}"'
echo "BATCH $1 FINISHED" >> $B/out/batch.log
