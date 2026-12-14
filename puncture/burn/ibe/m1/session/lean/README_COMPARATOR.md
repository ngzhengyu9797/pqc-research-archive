# Comparator runs for family 384 (M1 §3.4)

2026-12-14, session VM (Linux 6.8.0-1060-aws, 8 vCPU Intel Xeon, 31 GB, no GPU).

Checkout: `git worktree` of openai/math at `0a7d702ba75db81ba09de7600adeefcd637588c1`, directory `lean/`.
`lean-toolchain` = `leanprover/lean4:v4.34.1` (Lean commit `5045d0056413266e57c625dcd7c365b10e377c52`), elan 4.5.0.
`lake-manifest.json` untouched (sha256 `b0848e36…4168`), 60 packages, Mathlib `d13f23b723b8a846827a245b89c10fc7d3f11612`.
`lake update` was **not** run. Mathlib oleans from `lake exe cache get` (8,908 files); everything under `OAI/` was compiled
locally.

Tools (the current heads need newer Lean, so the last revisions compatible with 4.34 were used; in both the only local
edit is `lean-toolchain` → `v4.34.1`):

| Tool | Revision | sha256 of the binary |
|---|---|---|
| leanprover/comparator | `d03acab154d269c06e60e4de7e4cc85deebff94b` | `afa65e57a1770f5961efe7681626a9a1cd99705262421658abd30b705f66e4a2` |
| leanprover/lean4export | `076e8e57707e813375e8f9da8bf989799ace9680` (tag v4.34.0) | `8c5d64ba68f4d3a68b3bcb7e1c5f188e35ae573b29470b8d4530a62324c9ddd1` |
| Zouuup/landrun | `573aa723afb16bb1da2dbe24fc00df46cd0ad13b`, built with Go 1.23.4 | `cd3d09eb4d161c5a790568877cc77ca27e8786ddfe5f1728a5a12aee85fe9434` |

Challenge files: `ExtendedRiemannHypothesis.json` sha256 `e16a7bcb…af0d`, `HeckeArtin.json` `f7f315fa…816d`; neither
edited. Permitted axioms in both: `propext`, `Quot.sound`, `Classical.choice`. `enable_nanoda` is false in both, so only
the Lean default kernel replays the export (no second kernel).

Commands (`run_cmp.sh`, from `lean/`):

    lake env comparator ComparatorChallenges/ExtendedRiemannHypothesis.json
    lake env comparator ComparatorChallenges/HeckeArtin.json

| Run | Exit | Verdict line | Wall | CPU (user + sys) | Max RSS |
|---|---|---|---|---|---|
| ExtendedRiemannHypothesis | 0 | "Lean default kernel accepts the solution" / "Your solution is okay!" | 16:59.67 (10:48:16–11:05:16 UTC; includes about 10 min compiling the remaining OAI modules) | 3,315 s + 772 s | 8.54 GB |
| HeckeArtin | 0 | same | 7:10.96 | 418 s + 21 s | 8.50 GB |

Warnings seen:
- `declaration uses sorry` at the five challenge theorems. Expected: the challenge module states the theorems with
  `sorry`; Comparator checks that the solution module proves the same statements.
- `[landrun:warn] kernel supports Landlock ABI v4 …`: the sandbox does not enforce the ioctl/socket/signal scopes of
  later ABIs on this kernel. File-system sandboxing was active.
- `repository '.lake/packages/<name>' has local changes` for 11 dependency packages (belyi, iut, heights, …). These
  are the release's own compatibility patches (`lean/patches/<name>-lean4341.patch`, applied by `lakefile.lean`),
  which move those packages from older toolchains to 4.34.1. I did not apply or edit any patch. This is dependency
  drift relative to those packages' pinned commits, introduced by the release itself. The ERH modules import only
  `Mathlib` and `OAI` modules directly; I did not trace whether any of the patched packages is in their transitive
  closure.

Files here: `run_cmp.sh`, `setup.sh`, `run_cmp.out`, `cmp_*.filtered.log` (full logs minus the per-module
"Built"/"Replayed" progress lines), `full_log_sha256.txt`.

What a pass means: the three (resp. two) named theorems in the solution module have exactly the statements of the
challenge module, their proofs are accepted by the Lean 4.34.1 kernel, and they use no axiom beyond the three listed.
It does not show that the Lean statements say what the manuscript says (that is §3.3 of `M1.md`, partial), nor that the
manuscript's proof is the one formalised, nor anything about Lean's kernel or Mathlib's definitions being right.

Note added after the run: `run_cmp.sh` and `setup.sh` here differ from the scripts as run in two respects (they now exit
non-zero on failure, and `setup.sh` no longer downloads the elan installer; see `M1.md` §11 C16). The recorded run
installed elan 4.5.0 with the upstream `elan-init.sh` from the master branch, unverified.
