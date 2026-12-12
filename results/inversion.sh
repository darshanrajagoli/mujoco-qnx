#!/bin/bash
# Priority-inversion experiment, run as root inside Linux/WSL (SCHED_FIFO); QNX target via ssh.
# body prio 60, brain prio 10, CPU hogs prio 30 on every CPU, 20 s each run. Three cases:
#   linux      brain at 10 over a UNIX socket         (the default an engineer writes)
#   linux_fix  brain hand-raised to 70, above the hogs (Linux configured properly)
#   qnx        brain at 10 over MsgSend               (QNX: server inherits the client's priority)
set -u
# QHOGS: hog count on QNX (default 6, used with the 2-vCPU VM). ONLY=qnx skips the Linux runs.
# Matched-load rerun: CPUS=8 ./runvm.sh, then  QHOGS=10 ONLY=qnx OUT=results/inversion_matched ./inversion.sh
QHOGS=${QHOGS:-6}; ONLY=${ONLY:-all}
REPS=${REPS:-4}; X=${X:-/home/darshan/qnx/playground/playground/open_duck_mini_v2/xmls}
D=${D:-/home/darshan/qnx/duckrt-linux}; OUT=${OUT:-$PWD/inversion}; mkdir -p $OUT
KEY=${KEY:-/home/darshan/.ssh/id_ed25519}
QSSH="ssh -i $KEY -o UserKnownHostsFile=/home/darshan/.ssh/known_hosts -p 2222 root@localhost"
QSCP="scp -q -i $KEY -o UserKnownHostsFile=/home/darshan/.ssh/known_hosts -P 2222"
linux() {   # $1 name, $2 brain prio
  (cd $X; $D both -m scene_flat_terrain.xml -t 20 -p 60 -b $2 -o $OUT/$1.csv -q $OUT/$1.pose > $OUT/$1.json) & sleep 2
  for i in $(seq $(( $(nproc) + 2 ))); do $D hog -p 30 -t 22 & done; wait
  echo "$1 $(cat $OUT/$1.json)"
}
for r in $(seq $REPS); do
  if [ $ONLY != qnx ]; then linux linux_$r 10; linux linux_fix_$r 70; fi
  $QSSH "cd /data/duck/xmls; export LD_LIBRARY_PATH=/data/mj/lib; slay -f duckrt-qnx >/dev/null 2>&1
    on -p 10 /data/duck/duckrt-qnx brain -p 10 >/dev/null & sleep 1
    on -p 60 /data/duck/duckrt-qnx body -m scene_flat_terrain.xml -t 20 -p 60 -o /data/duck/q.csv -q /data/duck/q.pose > /data/duck/q.json & sleep 2
    for i in $(seq -s " " $QHOGS); do on -p 30 /data/duck/duckrt-qnx hog -p 30 -t 22 & done
    sleep 25; slay -f duckrt-qnx >/dev/null 2>&1; true"
  for e in csv pose json; do $QSCP root@localhost:/data/duck/q.$e $OUT/qnx_$r.$e; done
  echo "qnx_$r $(cat $OUT/qnx_$r.json)"
done
