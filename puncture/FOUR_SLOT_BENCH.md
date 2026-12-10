# Four-slot pool KEM: prototype and benchmark

Status: MEASURED on one machine. Research prototype only. The security claim is unchanged and conditional
(FOUR_SLOT_PROOF.md: unreviewed classical random-oracle argument; quantum chosen-ciphertext security open).
Not constant-time audited: the slot search and the comparison branch on public data and on accept/reject.

## What was built
`proto/fourslot.c` implements section 0 of FOUR_SLOT_PROOF.md on top of the pq-crystals Kyber AVX2 code
(Kyber768 parameters): 131,072 independent 32-byte seeds, shared matrix, slots = SHAKE128(u, pool digest),
session key read directly from SHA3-512(m, pool digest), explicit rejection, four seeds zeroed only after the
re-encryption check passes.

## Reproduce
    git clone https://github.com/pq-crystals/kyber ext/kyber && git -C ext/kyber checkout 3edd5af
    cd puncture/proto && make KYBER=../../ext/kyber/avx2
    ./test_fourslot
    taskset -c 2 ./bench_fourslot
Machine: Intel Xeon Platinum 8259CL @ 2.50 GHz (cloud VM), gcc 11.4.0, flags as in the upstream AVX2 Makefile
(-O3 -mavx2 -mbmi2 -mpopcnt -march=native -mtune=native -fomit-frame-pointer). Cycles are rdtsc ticks, 20,000
iterations per line, one pinned core, three runs. Random message bytes are drawn outside the timed region for
every line, including the ML-KEM lines.

## Verification (`./test_fourslot`)
1. Key agreement: 5,000/5,000 ciphertexts agree; the four seeds are zero afterwards; replay is rejected.
2. Ciphertext: 1,472 bytes (960 + 4 x 128).
3. One surviving slot: 4,000/4,000 decode (each of the four positions, 1,000 times).
4. Rejection: 2,500/2,500 single-bit changes rejected (u and each of v1..v4); all 131,072 seeds and flags
   byte-identical afterwards. A change to a slot that was not used for decoding is also rejected.

## Precomputation
- Sender caches: the pool (144 MiB), its 32-byte digest, and the expanded matrix (13.5k cycles to expand).
- Receiver caches: the same public data, plus 4 MiB of seeds. It re-derives one secret vector from its seed
  per decapsulation.
- ML-KEM-768 standard API: expands the matrix and hashes the public key on every encapsulation.
One-off costs, reported separately: pool generation 0.55 to 0.60 s (about 10.5k to 11.4k cycles per key);
pool hashing 0.82 s (13.5 cycles per byte, unvectorised SHAKE256).

## Results (median / p95 cycles; three runs)
| Operation | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| ML-KEM-768 encapsulation, standard API | 34,018 / 43,548 | 33,944 / 47,990 | 33,812 / 39,528 |
| ML-KEM-768 decapsulation, standard API | 38,024 / 51,210 | 38,080 / 50,680 | 38,010 / 49,730 |
| Single key, same precomputation as four-slot sender | 8,420 / 10,252 | 8,390 / 8,794 | 8,400 / 9,882 |
| Four-slot sender, fresh random slots (headline) | 25,102 / 37,004 | 31,342 / 47,346 | 25,292 / 35,648 |
| Four-slot sender, hot cache | 20,734 / 25,948 | 20,758 / 34,216 | 20,706 / 22,566 |
| Four-slot sender, fresh slots, matrix regenerated per call | 38,940 / 53,222 | 38,930 / 50,462 | 39,090 / 52,600 |
| Four-slot receiver, fresh random slots, accept and erase | 38,142 / 50,558 | 38,274 / 53,198 | 38,492 / 52,052 |
| Four-slot receiver, hot cache | 33,784 / 44,640 | 33,620 / 36,090 | 33,682 / 45,860 |

Sender ratio (medians):
- against ML-KEM-768 standard API: 0.74x, 0.92x, 0.75x with fresh slots; 0.61x hot; 1.15x if the sender
  regenerates the matrix per call as ML-KEM does.
- against a single key with the same precomputation: 3.0x to 3.7x fresh, 2.5x hot.
Receiver ratio against ML-KEM-768 decapsulation: 1.00x to 1.01x fresh, 0.89x hot.
Memory accesses (fresh minus hot): about 4,400 to 4,800 cycles on each side in runs 1 and 3; 10,600 on the
sender in run 2. The sender's fresh-slot median is the noisiest figure here; no huge pages were used.

## Reading
- The earlier 1.1x to 1.3x estimate was against the standard API with no cached matrix. Measured on that basis:
  1.15x. With the matrix cached the four-slot sender is below one standard encapsulation.
- That advantage is the precomputation, not the design: ML-KEM-768 with the same caching takes about 8,400
  cycles, and four slots cost about 12,300 more hot (slot hash over 993 bytes, one extra batch of noise, three
  extra inner products) plus about 4,500 for the pool reads.
- The four pool reads do not break the estimate, but they are 18 to 34 percent of the sender's time.

## Alwen et al. implementation, rerun locally
Source: http://131.174.142.4/kyber-mkem.tar.bz2 (the paper's URL), `avx2/bench_mkyber768`, built with gcc and the
Makefile's benchmark flags (the paper used clang), same machine and core.
| | Local rerun | Paper (Haswell, cross-machine) |
|---|---|---|
| Encapsulation, 1 recipient | 63,018 | 77,204 |
| Encapsulation, 2 recipients | 96,032 | 111,080 |
| Encapsulation, 10 recipients | 364,268 | 384,240 |
| Encapsulation, 4 recipients | about 163,000 (interpolated; their benchmark has no n = 4) | about 179,600 (interpolated) |
| Decapsulation, one recipient | 84,322 | 96,920 |
| Ciphertext, 4 recipients | 2,948 B | 2,948 B |
Four recipients there are about 4.8x a standard ML-KEM-768 encapsulation on this machine, against 0.74x to
0.92x for the four-slot sender. The comparison is not like for like: their scheme carries a proved
adaptive-corruption guarantee in the quantum random-oracle model, does not cache per-recipient work in their
benchmark, and I did not profile where their per-recipient cycles go.

## Limits
- One machine, a cloud VM, rdtsc ticks; not a constant-time or hardened implementation.
- Cold-cache figures depend on the memory system; a phone or a pool on flash storage would differ.
- The pool digest check on download (0.8 s) and distribution of 144 MiB per recipient are outside the benchmark.
