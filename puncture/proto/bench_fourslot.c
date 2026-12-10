#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <x86intrin.h>
#include "fourslot.h"
#include "kem.h"
#include "fips202.h"
#include "randombytes.h"
#define IT 20000
static int cmp(const void *x, const void *y) { uint64_t a = *(const uint64_t *)x, b = *(const uint64_t *)y; return (a > b) - (a < b); }
static uint64_t med, p95;
static void stat(uint64_t *t, const char *name) {
  qsort(t, IT, sizeof *t, cmp); med = t[IT/2]; p95 = t[IT*95/100];
  printf("%-58s median %7llu  p95 %7llu\n", name, (unsigned long long)med, (unsigned long long)p95);
}
static double now(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + ts.tv_nsec*1e-9; }

int main(void) {
  static uint64_t t[IT];
  fs_pub pub; fs_sec sec;
  pub.pool = malloc((size_t)FS_N*FS_TBYTES); sec.seeds = malloc((size_t)FS_N*32); sec.alive = malloc(FS_N);
  uint8_t *seeds0 = malloc((size_t)FS_N*32);
  uint8_t (*ms)[32] = malloc((size_t)IT*32), (*cts)[FS_CTBUF] = malloc((size_t)IT*FS_CTBUF);
  uint8_t ct[FS_CTBUF], K[32], K2[32];
  uint64_t c0; double w0;

  w0 = now(); c0 = __rdtsc(); fs_pool_gen(&pub, &sec);
  printf("pool generation (%u keys, %.1f MiB public, %.1f MiB seeds): %.2f s, %.0f cycles per key\n", FS_N,
         FS_N*(double)FS_TBYTES/1048576, FS_N*32.0/1048576, now()-w0, (double)(__rdtsc()-c0)/FS_N);
  w0 = now(); c0 = __rdtsc(); fs_pool_hash(&pub);
  printf("pool hashing (SHAKE256 over %.1f MiB, once per party): %.2f s, %.2f cycles per byte\n",
         FS_N*(double)FS_TBYTES/1048576, now()-w0, (double)(__rdtsc()-c0)/((double)FS_N*FS_TBYTES));
  c0 = __rdtsc(); for(int i=0;i<1000;i++) fs_expand_at(&pub);
  printf("A^T expansion from rho (cached once by sender and receiver): %llu cycles\n\n", (unsigned long long)((__rdtsc()-c0)/1000));
  memcpy(seeds0, sec.seeds, (size_t)FS_N*32);
  randombytes((uint8_t *)ms, (size_t)IT*32);

  /* ---- ML-KEM-768 baselines (same objects, same flags) ---- */
  uint8_t pk[KYBER_PUBLICKEYBYTES], sk[KYBER_SECRETKEYBYTES], bct[KYBER_CIPHERTEXTBYTES+16];
  crypto_kem_keypair(pk, sk);
  for(int i=0;i<IT;i++) { c0 = __rdtsc(); crypto_kem_enc_derand(bct, K, pk, ms[i]); t[i] = __rdtsc()-c0; }
  stat(t, "ML-KEM-768 encapsulation (standard API)"); uint64_t b_enc = med;
  for(int i=0;i<IT;i++) { crypto_kem_enc_derand(bct, K, pk, ms[i]); c0 = __rdtsc(); crypto_kem_dec(K2, bct, sk); t[i] = __rdtsc()-c0; if(memcmp(K,K2,32)) return 1; }
  stat(t, "ML-KEM-768 decapsulation (standard API)"); uint64_t b_dec = med;
  for(int i=0;i<IT;i++) { c0 = __rdtsc(); base_enc_pre(bct, K, &pub, pub.pool, ms[i]); t[i] = __rdtsc()-c0; }
  stat(t, "single-key encapsulation, cached A^T and key digest"); uint64_t b_pre = med;

  /* ---- four-slot sender ---- */
  for(int i=0;i<IT;i++) { c0 = __rdtsc(); fs_enc_core(cts[i], K, &pub, ms[i], 0); t[i] = __rdtsc()-c0; }
  stat(t, "four-slot sender, fresh random slots (HEADLINE)"); uint64_t s_cold = med, s_cold95 = p95;
  for(int i=0;i<IT;i++) { fs_enc_core(ct, K, &pub, ms[i], 0); c0 = __rdtsc(); fs_enc_core(ct, K, &pub, ms[i], 0); t[i] = __rdtsc()-c0; }
  stat(t, "four-slot sender, hot cache (same slots just read)"); uint64_t s_hot = med;
  for(int i=0;i<IT;i++) { c0 = __rdtsc(); fs_enc_core(ct, K, &pub, ms[i], 1); t[i] = __rdtsc()-c0; }
  stat(t, "four-slot sender, fresh slots, A^T regenerated per call"); uint64_t s_regen = med;

  /* ---- four-slot receiver (state restored outside the timed region) ---- */
  uint32_t idx[FS_SLOTS];
  for(int i=0;i<IT;i++) {
    c0 = __rdtsc(); int r = fs_dec(K2, cts[i], &pub, &sec); t[i] = __rdtsc()-c0;
    if(r) return 2;
    fs_slots(idx, cts[i], pub.h);
    for(int j=0;j<4;j++) { memcpy(sec.seeds+(size_t)idx[j]*32, seeds0+(size_t)idx[j]*32, 32); sec.alive[idx[j]] = 1; }
  }
  stat(t, "four-slot receiver, fresh random slots, accept + erase"); uint64_t r_cold = med, r_cold95 = p95;
  for(int i=0;i<IT;i++) {
    fs_slots(idx, cts[i], pub.h);
    fs_dec(K2, cts[i], &pub, &sec);
    for(int j=0;j<4;j++) { memcpy(sec.seeds+(size_t)idx[j]*32, seeds0+(size_t)idx[j]*32, 32); sec.alive[idx[j]] = 1; }
    c0 = __rdtsc(); int r = fs_dec(K2, cts[i], &pub, &sec); t[i] = __rdtsc()-c0;
    if(r) return 3;
    for(int j=0;j<4;j++) { memcpy(sec.seeds+(size_t)idx[j]*32, seeds0+(size_t)idx[j]*32, 32); sec.alive[idx[j]] = 1; }
  }
  stat(t, "four-slot receiver, hot cache"); uint64_t r_hot = med;

  printf("\nsender ratio vs ML-KEM-768 standard API:   fresh slots %.2fx (p95 %.2fx), hot %.2fx, A^T regenerated %.2fx\n",
         (double)s_cold/b_enc, (double)s_cold95/b_enc, (double)s_hot/b_enc, (double)s_regen/b_enc);
  printf("sender ratio vs equally precomputed single key: fresh slots %.2fx, hot %.2fx\n", (double)s_cold/b_pre, (double)s_hot/b_pre);
  printf("receiver ratio vs ML-KEM-768 decapsulation: fresh slots %.2fx (p95 %.2fx), hot %.2fx\n", (double)r_cold/b_dec, (double)r_cold95/b_dec, (double)r_hot/b_dec);
  printf("memory-access cost: sender %lld cycles, receiver %lld cycles (fresh minus hot medians)\n", (long long)(s_cold-s_hot), (long long)(r_cold-r_hot));
  printf("ciphertext %d B (ML-KEM-768: %d B); public pool %.1f MiB; receiver seeds %.1f MiB\n", FS_CTBYTES, KYBER_CIPHERTEXTBYTES, FS_N*(double)FS_TBYTES/1048576, FS_N*32.0/1048576);
  return 0;
}
