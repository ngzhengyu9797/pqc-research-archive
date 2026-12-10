#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <x86intrin.h>
#include "fourslot.h"
#include "kem.h"
#include "randombytes.h"
#define IT 20000
static int cmp(const void *x, const void *y) { uint64_t a = *(const uint64_t *)x, b = *(const uint64_t *)y; return (a > b) - (a < b); }
static uint64_t stat(uint64_t *t, const char *name) {
  qsort(t, IT, sizeof *t, cmp);
  printf("%-62s median %7llu  p95 %7llu\n", name, (unsigned long long)t[IT/2], (unsigned long long)t[IT*95/100]);
  return t[IT/2];
}
#define RESTORE(i) do { for(int j_=0;j_<4;j_++) { memcpy(sec.seeds+(size_t)idx[j_]*32, seeds0+(size_t)idx[j_]*32, 32); sec.alive[idx[j_]] = 1; } } while(0)
int main(void) {
  static uint64_t t[IT];
  fs_pub pub; fs_sec sec;
  pub.pool = malloc((size_t)FS_N*FS_TBYTES); sec.seeds = malloc((size_t)FS_N*32); sec.alive = malloc(FS_N);
  uint8_t *seeds0 = malloc((size_t)FS_N*32);
  uint8_t (*ms)[32] = malloc((size_t)IT*32), (*cs)[32] = malloc((size_t)IT*32);
  uint8_t (*cts)[BURN_CTBYTES+16] = malloc((size_t)IT*(BURN_CTBYTES+16));
  uint8_t (*fct)[FS_CTBUF] = malloc((size_t)IT*FS_CTBUF);
  uint8_t K[32], K2[32]; uint64_t c0; uint32_t idx[FS_SLOTS];
  fs_pool_gen(&pub, &sec); fs_pool_hash(&pub);
  memcpy(seeds0, sec.seeds, (size_t)FS_N*32);
  randombytes((uint8_t *)ms, (size_t)IT*32); randombytes((uint8_t *)cs, (size_t)IT*32);

  /* correctness */
  int okc = 0, rej = 0, fb = 0, replay = 0;
  for(int i=0;i<5000;i++) {
    burn_enc(cts[i], K, &pub, ms[i], cs[i]);
    burn_slots_pub(idx, cts[i], pub.h);
    okc += (burn_dec(K2, cts[i], &pub, &sec)==0 && !memcmp(K,K2,32));
    replay += (burn_dec(K2, cts[i], &pub, &sec)==-1);
    RESTORE(i);
    /* fallback: kill slot 0..2 first, only the last survives */
    for(int j=0;j<3;j++) sec.alive[idx[j]] = 0;
    fb += (burn_dec(K2, cts[i], &pub, &sec)==0 && !memcmp(K,K2,32));
    RESTORE(i);
    /* tamper: flip one bit anywhere; must reject AND burn all four */
    uint8_t bad[BURN_CTBYTES+16]; memcpy(bad, cts[i], BURN_CTBYTES);
    unsigned pos = (unsigned)(ms[i][0] | ms[i][1]<<8) % (FS_SLOTS*FS_VBYTES+32) + FS_UBYTES;   /* in v or tag: same slots */
    bad[pos] ^= 1 << (ms[i][2]&7);
    int r = burn_dec(K2, bad, &pub, &sec), burned = 1;
    for(int j=0;j<4;j++) burned &= !sec.alive[idx[j]];
    rej += (r==-1 && burned);
    RESTORE(i);
  }
  printf("agree %d/5000, replay rejected %d/5000, last-slot fallback %d/5000, tamper rejected+burned %d/5000\n", okc, replay, fb, rej);

  uint8_t pk[KYBER_PUBLICKEYBYTES], sk[KYBER_SECRETKEYBYTES], bct[KYBER_CIPHERTEXTBYTES+16];
  crypto_kem_keypair(pk, sk);
  for(int i=0;i<IT;i++) { c0 = __rdtsc(); crypto_kem_enc_derand(bct, K, pk, ms[i]); t[i] = __rdtsc()-c0; }
  uint64_t b_enc = stat(t, "ML-KEM-768 encapsulation (standard API)");
  for(int i=0;i<IT;i++) { crypto_kem_enc_derand(bct, K, pk, ms[i]); c0 = __rdtsc(); crypto_kem_dec(K2, bct, sk); t[i] = __rdtsc()-c0; }
  uint64_t b_dec = stat(t, "ML-KEM-768 decapsulation (standard API)");

  for(int i=0;i<IT;i++) { c0 = __rdtsc(); fs_enc_core(fct[i], K, &pub, ms[i], 0); t[i] = __rdtsc()-c0; }
  uint64_t f_enc = stat(t, "four-slot FO sender, fresh slots");
  for(int i=0;i<IT;i++) {
    c0 = __rdtsc(); int r = fs_dec(K2, fct[i], &pub, &sec); t[i] = __rdtsc()-c0; if(r) return 2;
    fs_slots(idx, fct[i], pub.h); RESTORE(i);
  }
  uint64_t f_dec = stat(t, "four-slot FO receiver, fresh slots");

  for(int i=0;i<IT;i++) { c0 = __rdtsc(); burn_enc(cts[i], K, &pub, ms[i], cs[i]); t[i] = __rdtsc()-c0; }
  uint64_t s = stat(t, "burn sender, fresh slots");
  for(int i=0;i<IT;i++) {
    c0 = __rdtsc(); int r = burn_dec(K2, cts[i], &pub, &sec); t[i] = __rdtsc()-c0; if(r) return 3;
    burn_slots_pub(idx, cts[i], pub.h); RESTORE(i);
  }
  uint64_t r1 = stat(t, "burn receiver, fresh slots, accept (first slot alive)");
  for(int i=0;i<IT;i++) {
    burn_slots_pub(idx, cts[i], pub.h); burn_dec(K2, cts[i], &pub, &sec); RESTORE(i);
    c0 = __rdtsc(); int r = burn_dec(K2, cts[i], &pub, &sec); t[i] = __rdtsc()-c0; if(r) return 4;
    RESTORE(i);
  }
  uint64_t r2 = stat(t, "burn receiver, hot cache");
  for(int i=0;i<IT;i++) {
    cts[i][FS_CTBYTES] ^= 1; burn_slots_pub(idx, cts[i], pub.h);
    c0 = __rdtsc(); int r = burn_dec(K2, cts[i], &pub, &sec); t[i] = __rdtsc()-c0; if(r!=-1) return 5;
    RESTORE(i);
  }
  uint64_t r3 = stat(t, "burn receiver, worst case: bad tag, all four slots tried");
  printf("\nburn sender   / ML-KEM enc: %.2fx   (four-slot FO sender %.2fx)\n", (double)s/b_enc, (double)f_enc/b_enc);
  printf("burn receiver / ML-KEM dec: %.2fx fresh, %.2fx hot, %.2fx worst case   (four-slot FO receiver %.2fx)\n",
         (double)r1/b_dec, (double)r2/b_dec, (double)r3/b_dec, (double)f_dec/b_dec);
  printf("ciphertext %d B\n", BURN_CTBYTES);
  return 0;
}
