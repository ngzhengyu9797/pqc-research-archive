#!/bin/sh
# predeclared run of exp_gs.py: 2 moduli x 8 seeds x 5000 norm passes (see exp_gs.py docstring)
cd "$(dirname "$0")"
for k in 0 1; do
  q=$([ $k = 0 ] && echo 16760833 || echo 8380417)
  for i in 0 1 2 3 4 5 6 7; do
    s=$((2026121400 + 100 * k + i)); echo "$q $s"
  done
done | xargs -P 8 -L 1 sh -c 'python3 exp_gs.py $0 $1 5000 out/gs/gs_q$0_$1.json.gz'
