#!/bin/bash
# disposable checkout of openai/math@0a7d702 lean/, pinned manifest (no `lake update`), build of the two solution modules
set -x
cd ~/m1work/lean
date -u
[ -d co ] || git -C ~/repos/math worktree add --detach ~/m1work/lean/co 0a7d702ba75db81ba09de7600adeefcd637588c1
cd co/lean
sha256sum lake-manifest.json lean-toolchain lakefile.lean
command -v elan || curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain none
export PATH=$HOME/.elan/bin:$PATH
elan --version; lake --version; lean --version
date -u
/usr/bin/time -v lake exe cache get 2>&1 | tail -40
date -u
/usr/bin/time -v lake build OAI.NumberTheory.ExtendedRiemannHypothesis.FormalConjectures OAI.NumberTheory.ExtendedRiemannHypothesis.Main ComparatorChallenges.ExtendedRiemannHypothesis ComparatorChallenges.HeckeArtin 2>&1 | tail -200
date -u
