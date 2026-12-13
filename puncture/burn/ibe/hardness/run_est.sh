#!/bin/sh
# Reproduce est_67e4e7d.txt: needs docker, sagemath/sagemath:latest, and malb/lattice-estimator at 67e4e7d in $LE.
LE=${LE:-$HOME/le}; D=$(cd "$(dirname "$0")" && pwd); mkdir -p "$D/est_raw"; cd "$D"
run() { docker run --rm --entrypoint bash -v "$LE":/le:ro -v "$D":/w:ro sagemath/sagemath:latest -c "cp /w/est.sage /tmp/ && cd /tmp && /home/sage/sage/sage est.sage $1"; }
n=$(run list | tail -1)
for i in $(seq 0 $((n-1))); do echo $i; done | xargs -P ${JOBS:-8} -I{} sh -c "docker run --rm --entrypoint bash -v $LE:/le:ro -v $D:/w:ro sagemath/sagemath:latest -c 'cp /w/est.sage /tmp/ && cd /tmp && /home/sage/sage/sage est.sage {}' > est_raw/{}.txt 2>&1"
for i in $(seq 0 $((n-1))); do cat est_raw/$i.txt; done > est_67e4e7d.txt
