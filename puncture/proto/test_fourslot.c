#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "fourslot.h"
#include "randombytes.h"
#define CHECK(c, msg) do { if(!(c)) { printf("FAIL: %s (line %d)\n", msg, __LINE__); return 1; } } while(0)

int main(void) {
  fs_pub pub; fs_sec sec;
  pub.pool = malloc((size_t)FS_N*FS_TBYTES); sec.seeds = malloc((size_t)FS_N*32); sec.alive = malloc(FS_N);
  uint8_t *seeds0 = malloc((size_t)FS_N*32), *alive0 = malloc(FS_N);
  fs_pool_gen(&pub, &sec); fs_pool_hash(&pub);
  memcpy(seeds0, sec.seeds, (size_t)FS_N*32); memcpy(alive0, sec.alive, FS_N);
  uint8_t ct[FS_CTBUF], ct2[FS_CTBUF], m[32], K[32], K2[32];
  uint32_t idx[FS_SLOTS];
  static const uint8_t zero[32];

  /* 1. key agreement, erasure after acceptance, replay rejected */
  enum { T1 = 5000 };
  int spent_hit = 0;
  for(int i=0;i<T1;i++) {
    randombytes(m, 32);
    fs_enc_core(ct, K, &pub, m, 0);
    fs_slots(idx, ct, pub.h);
    CHECK(idx[0]!=idx[1] && idx[0]!=idx[2] && idx[0]!=idx[3] && idx[1]!=idx[2] && idx[1]!=idx[3] && idx[2]!=idx[3], "slots distinct");
    int alive = 0; for(int j=0;j<4;j++) alive += sec.alive[idx[j]];
    if(alive < 4) spent_hit++;
    int r = fs_dec(K2, ct, &pub, &sec);
    if(alive == 0) { CHECK(r==-1, "all-spent ciphertext rejected"); continue; }
    CHECK(r==0 && !memcmp(K, K2, 32), "key agreement");
    for(int j=0;j<4;j++) CHECK(!sec.alive[idx[j]] && !memcmp(sec.seeds+(size_t)idx[j]*32, zero, 32), "four seeds erased");
    CHECK(fs_dec(K2, ct, &pub, &sec)==-1, "replay rejected");
  }
  printf("1. key agreement: %d/%d accepted ciphertexts agree; seeds erased; replays rejected (%d ciphertexts had a spent slot)\n", T1, T1, spent_hit);
  printf("2. ciphertext bytes: %d (u %d + 4 x %d)\n", FS_CTBYTES, FS_UBYTES, FS_VBYTES);
  CHECK(FS_CTBYTES==1472, "ciphertext is 1472 bytes");
  /* regen_at variant produces the identical ciphertext */
  randombytes(m, 32); fs_enc_core(ct, K, &pub, m, 0); fs_enc_core(ct2, K2, &pub, m, 1);
  CHECK(!memcmp(ct, ct2, FS_CTBYTES) && !memcmp(K, K2, 32), "cached and regenerated A^T agree");

  /* 3. decoding with exactly one surviving slot, for each position */
  memcpy(sec.seeds, seeds0, (size_t)FS_N*32); memcpy(sec.alive, alive0, FS_N);
  enum { T3 = 1000 };
  for(int i=0;i<T3;i++) for(int keep=0;keep<4;keep++) {
    randombytes(m, 32); fs_enc_core(ct, K, &pub, m, 0); fs_slots(idx, ct, pub.h);
    for(int j=0;j<4;j++) if(j!=keep) { memset(sec.seeds+(size_t)idx[j]*32, 0, 32); sec.alive[idx[j]] = 0; }
    CHECK(fs_dec(K2, ct, &pub, &sec)==0 && !memcmp(K, K2, 32), "decoding with one surviving slot");
    for(int j=0;j<4;j++) { memcpy(sec.seeds+(size_t)idx[j]*32, seeds0+(size_t)idx[j]*32, 32); sec.alive[idx[j]] = 1; }
  }
  printf("3. one surviving slot: %d/%d decode correctly (each of the 4 positions x %d)\n", 4*T3, 4*T3, T3);
  /* all four spent */
  randombytes(m, 32); fs_enc_core(ct, K, &pub, m, 0); fs_slots(idx, ct, pub.h);
  for(int j=0;j<4;j++) sec.alive[idx[j]] = 0;
  CHECK(fs_dec(K2, ct, &pub, &sec)==-1, "all four spent -> reject");
  for(int j=0;j<4;j++) sec.alive[idx[j]] = 1;

  /* 4. rejection leaves the slot state intact: flip one bit in every region, for every surviving-slot choice */
  CHECK(!memcmp(sec.seeds, seeds0, (size_t)FS_N*32) && !memcmp(sec.alive, alive0, FS_N), "state restored");
  enum { T4 = 500 };
  int rej = 0, tot = 0;
  for(int i=0;i<T4;i++) {
    randombytes(m, 32); fs_enc_core(ct, K, &pub, m, 0);
    for(int region=0;region<5;region++) {
      uint8_t rb[3]; randombytes(rb, 3);
      size_t off = region==0 ? (rb[0] | rb[1]<<8) % FS_UBYTES : FS_UBYTES + (region-1)*FS_VBYTES + rb[0] % FS_VBYTES;
      memcpy(ct2, ct, FS_CTBYTES); ct2[off] ^= 1 << (rb[2] & 7);
      tot++; rej += fs_dec(K2, ct2, &pub, &sec)==-1;
    }
  }
  CHECK(rej==tot, "every tampered ciphertext rejected");
  CHECK(!memcmp(sec.seeds, seeds0, (size_t)FS_N*32) && !memcmp(sec.alive, alive0, FS_N), "state intact after rejections");
  printf("4. rejection: %d/%d tampered ciphertexts rejected (u and each of v1..v4); all %u seeds and flags unchanged afterwards\n", rej, tot, FS_N);
  /* tamper a slot that is not the one used for decoding, with earlier slots spent */
  randombytes(m, 32); fs_enc_core(ct, K, &pub, m, 0); fs_slots(idx, ct, pub.h);
  sec.alive[idx[0]] = 0; memcpy(ct2, ct, FS_CTBYTES); ct2[FS_UBYTES+3*FS_VBYTES+5] ^= 4;
  CHECK(fs_dec(K2, ct2, &pub, &sec)==-1 && sec.alive[idx[1]] && sec.alive[idx[2]] && sec.alive[idx[3]], "unused-slot tamper rejected, nothing erased");
  CHECK(fs_dec(K2, ct, &pub, &sec)==0 && !memcmp(K, K2, 32), "original still decodes afterwards");
  printf("ALL CHECKS PASSED\n");
  return 0;
}
