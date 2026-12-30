#!/bin/bash
# each line: SPREAD FIN INTRA MINSCALE RESET from to outname cfgpath startpot
cd /home/claude/qlab
B=/home/claude/qlab/runs/research/checker529
run1() { set -- $1; C529_SPREAD=${1/-/} C529_FIN=${2/-/} C529_INTRA=$3 C529_MINSCALE=$4 C529_RESET=$5 python3 $B/replay529b.py 1 $6 $7 $B/out/$8.json $9 ${10} > $B/out/$8.log 2>&1; echo "$8 done $(tail -1 $B/out/$8.log)" >> $B/out/batch.log; }
export -f run1; export B
grep -v '^#' $1 | xargs -P 2 -I{} bash -c 'run1 "{}"'
echo "BATCH $1 FINISHED" >> $B/out/batch.log
