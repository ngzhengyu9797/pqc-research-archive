#!/bin/bash
cd ~/repos/pqc-research-archive/puncture/burn/ibe/extract; export FALCON_PY=~/repos/cipher-novelty/ext/falcon.py; unset KEYDIR
A=~/ibe_keys_2048/p2_q16760833; B=~/ibe_keys_2048/p2_q8380417
Q2048=16760833 KEYDIR2048=$A python3 p2_setup.py regress 101 48 > ~/p2_logs/regress_101.out 2>&1 &
Q2048=16760833 KEYDIR2048=$A python3 p2_setup.py regress -101 48 > ~/p2_logs/regress_101_f1.out 2>&1 &
Q2048=16760833 KEYDIR2048=$A python3 p2_setup.py regress 2026121491 48 > ~/p2_logs/regress_2026121491.out 2>&1 &
wait
for base in 2026121501 2026121509; do
 for i in 0 1 2 3 4 5 6 7; do Q2048=16760833 KEYDIR2048=$A python3 p2_setup.py fresh $((base+i)) 32 64 > ~/p2_logs/fresh_q24_$((base+i)).out 2>&1 & done; wait
done
for i in 1 2 3 4 5 6 7 8; do Q2048=8380417 KEYDIR2048=$B python3 p2_setup.py fresh $((2026121550+i)) 32 64 > ~/p2_logs/fresh_q23_$((2026121550+i)).out 2>&1 & done; wait
echo done > ~/p2_logs/DONE
