cd ~/repos/pqc-research-archive/puncture/burn/ibe/extract; export FALCON_PY=~/repos/cipher-novelty/ext/falcon.py; unset KEYDIR
seq 2026121601 2026121899 | xargs -P 7 -I{} sh -c 'Q2048=16760833 KEYDIR2048=$HOME/ibe_keys_2048/p3_trial python3 p3_setup.py first {} > $HOME/p3_logs/first_{}.out 2>&1'
