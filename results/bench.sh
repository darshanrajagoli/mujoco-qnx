#!/bin/bash
# Reproduce the Linux-vs-QNX duck benchmark. Run from WSL; QNX VM reachable at localhost:2222.
set -u
OUT=${OUT:-$HOME/qnx/bench/reps}; REPS=${REPS:-5}; T=${T:-30}
mkdir -p $OUT; cd ~/qnx/playground/playground/open_duck_mini_v2/xmls
QSSH="ssh -p 2222 root@localhost"
$QSSH "slay -f duckrt-qnx >/dev/null 2>&1; cd /data/duck/xmls; LD_LIBRARY_PATH=/data/mj/lib nohup /data/duck/duckrt-qnx brain -p 50 >/dev/null 2>&1 &" ; sleep 1
hog_linux() { for i in $(seq 8); do (timeout $((T+6)) sh -c "while :; do :; done" &); done; }
for r in $(seq $REPS); do
  echo "{\"rep\":$r,\"cond\":\"linux_idle\",\"r\":$(~/qnx/duckrt-linux both -m scene_flat_terrain.xml -t $T -o $OUT/linux_idle_$r.csv)}"
  hog_linux
  echo "{\"rep\":$r,\"cond\":\"linux_load\",\"r\":$(~/qnx/duckrt-linux both -m scene_flat_terrain.xml -t $T -o $OUT/linux_load_$r.csv)}"
  sleep 7
  echo "{\"rep\":$r,\"cond\":\"qnx_idle\",\"r\":$($QSSH "cd /data/duck/xmls; LD_LIBRARY_PATH=/data/mj/lib /data/duck/duckrt-qnx body -m scene_flat_terrain.xml -t $T -p 60 -o /data/duck/qi_$r.csv")}"
  echo "{\"rep\":$r,\"cond\":\"qnx_load\",\"r\":$($QSSH "for i in 1 2 3 4 5 6 7 8; do (sh -c 'while :; do :; done' &); done; cd /data/duck/xmls; LD_LIBRARY_PATH=/data/mj/lib /data/duck/duckrt-qnx body -m scene_flat_terrain.xml -t $T -p 60 -o /data/duck/ql_$r.csv; slay -f sh >/dev/null 2>&1")}"
  scp -P 2222 -q root@localhost:/data/duck/qi_$r.csv $OUT/qnx_idle_$r.csv; scp -P 2222 -q root@localhost:/data/duck/ql_$r.csv $OUT/qnx_load_$r.csv
done
