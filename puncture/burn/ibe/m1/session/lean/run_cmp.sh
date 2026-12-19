#!/bin/bash
# the two Comparator runs of the brief, verbatim commands, from co/lean (openai/math@0a7d702, manifest untouched, no `lake update`)
export PATH=$HOME/.elan/bin:$HOME/m1work/tools/comparator/.lake/build/bin:$HOME/m1work/tools/lean4export/.lake/build/bin:$HOME/m1work/tools/landrun:$PATH
cd ~/m1work/lean/co/lean || { echo "cannot cd to ~/m1work/lean/co/lean" >&2; exit 2; }   # guard added in the addendum (Astra's follow-up review)
fail=0   # initialised in the addendum: an inherited environment variable `fail` can no longer decide the exit code
for c in ExtendedRiemannHypothesis HeckeArtin; do
  echo "=== $c start $(date -u +%FT%TZ)"
  /usr/bin/time -v lake env comparator ComparatorChallenges/$c.json > ~/m1work/lean/cmp_$c.log 2>&1
  rc=$?; echo "=== $c exit $rc end $(date -u +%FT%TZ)"
  [ $rc -eq 0 ] || fail=1
done
exit $fail   # added after the recorded run (Devin Review): a failed Comparator check now fails the script
