#!/bin/bash
# disposable checkout of openai/math@0a7d702 lean/, pinned manifest (no `lake update`), build of the two solution modules
set -x -o pipefail   # pipefail added after the recorded run: a failed build now fails the script
set -e
cd ~/m1work/lean
date -u
[ -d co ] || git -C ~/repos/math worktree add --detach ~/m1work/lean/co 0a7d702ba75db81ba09de7600adeefcd637588c1
cd co/lean
sha256sum lake-manifest.json lean-toolchain lakefile.lean
# elan must already be installed (https://github.com/leanprover/elan releases; verify the release checksum).
# The recorded run installed elan 4.5.0 by piping the unpinned master elan-init.sh into sh; that line was removed
# after Devin Review: do not execute an unverified installer.
command -v elan || { echo "install elan first" >&2; exit 1; }
export PATH=$HOME/.elan/bin:$PATH
elan --version; lake --version; lean --version
date -u
/usr/bin/time -v lake exe cache get 2>&1 | tail -40
date -u
/usr/bin/time -v lake build OAI.NumberTheory.ExtendedRiemannHypothesis.FormalConjectures OAI.NumberTheory.ExtendedRiemannHypothesis.Main ComparatorChallenges.ExtendedRiemannHypothesis ComparatorChallenges.HeckeArtin 2>&1 | tail -200
date -u
