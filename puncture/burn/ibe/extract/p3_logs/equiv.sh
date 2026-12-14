cd ~/repos/pqc-research-archive/puncture/burn/ibe/extract; export FALCON_PY=~/repos/cipher-novelty/ext/falcon.py; unset KEYDIR
K=~/ibe_keys_2048
j(){ Q2048=$1 KEYDIR2048=$K/$2 python3 p3_setup.py equiv $3 > ~/p3_logs/equiv_$1_$3.out 2>&1; }
( j 16760833 p3_q24 even_1; j 16760833 p3_q24 solvable_1; j 16760833 p2_q16760833 key_101; j 16760833 p2_q16760833 key_-101; j 16760833 p2_q16760833 fresh_2026121501 ) &
( j 8380417 p3_q23 even_1; j 8380417 p3_q23 solvable_1; j 8380417 p2_q8380417 key_-2026121304; j 8380417 p2_q8380417 fresh_2026121551; j 16760833 p2_q16760833 key_2026121491; j 16760833 p2_q16760833 key_2026121409 ) &
wait
