#!/bin/sh
# Reproduce ${S}_67e4e7d.txt: needs docker, sagemath/sagemath:latest, and malb/lattice-estimator at 67e4e7d in $LE.
S=${1:-est}; LE=${LE:-$HOME/le}; D=$(cd "$(dirname "$0")" && pwd); mkdir -p "$D/${S}_raw"; cd "$D"
run() { docker run --rm --entrypoint bash -v "$LE":/le:ro -v "$D":/w:ro sagemath/sagemath:latest -c "cp /w/$S.sage /tmp/ && cd /tmp && /home/sage/sage/sage $S.sage $1"; }
n=$(run list | tail -1)
for i in $(seq 0 $((n-1))); do echo $i; done | xargs -P ${JOBS:-8} -I{} sh -c "docker run --rm --entrypoint bash -v $LE:/le:ro -v $D:/w:ro sagemath/sagemath:latest -c 'cp /w/$S.sage /tmp/ && cd /tmp && /home/sage/sage/sage $S.sage {}' > ${S}_raw/{}.txt 2>&1"
for i in $(seq 0 $((n-1))); do cat ${S}_raw/$i.txt; done > ${S}_67e4e7d.txt
