#include <string.h>
#include <stdlib.h>
#include "fourslot.h"
#include "indcpa.h"
#include "poly.h"
#include "symmetric.h"
#include "fips202.h"
#include "randombytes.h"

void fs_expand_at(fs_pub *pub) { gen_matrix(pub->at, pub->rho, 1); }

static void derive_s(polyvec *s, poly *e3, const uint8_t seed[32]) {
  poly_getnoise_eta1_4x(s->vec+0, s->vec+1, s->vec+2, e3, seed, 0, 1, 2, 3);
  polyvec_ntt(s);
  polyvec_reduce(s);
}

void fs_pool_gen(fs_pub *pub, fs_sec *sec) {
  polyvec a[KYBER_K], s, e, t; poly d0, d1;
  randombytes(pub->rho, 32);
  randombytes(sec->seeds, (size_t)FS_N*32);
  memset(sec->alive, 1, FS_N);
  gen_matrix(a, pub->rho, 0);
  for(uint32_t i=0;i<FS_N;i++) {
    const uint8_t *seed = sec->seeds + (size_t)i*32;
    derive_s(&s, e.vec+0, seed);
    poly_getnoise_eta1_4x(e.vec+1, e.vec+2, &d0, &d1, seed, 4, 5, 6, 7);
    polyvec_ntt(&e);
    for(int j=0;j<KYBER_K;j++) { polyvec_basemul_acc_montgomery(&t.vec[j], &a[j], &s); poly_tomont(&t.vec[j]); }
    polyvec_add(&t, &t, &e);
    polyvec_reduce(&t);
    polyvec_tobytes(pub->pool + (size_t)i*FS_TBYTES, &t);
  }
  fs_expand_at(pub);
}

void fs_pool_hash(fs_pub *pub) {
  keccak_state st;
  shake256_init(&st);                      /* incremental; 32-byte output used as the pool digest */
  shake256_absorb(&st, pub->rho, 32);
  shake256_absorb(&st, pub->pool, (size_t)FS_N*FS_TBYTES);
  shake256_finalize(&st);
  shake256_squeeze(pub->h, 32, &st);
}

void fs_slots(uint32_t idx[FS_SLOTS], const uint8_t *u, const uint8_t h[32]) {
  uint8_t in[1+32+FS_UBYTES], out[SHAKE128_RATE];
  keccak_state st;
  in[0] = 0x53; memcpy(in+1, h, 32); memcpy(in+33, u, FS_UBYTES);
  shake128_absorb_once(&st, in, sizeof in);
  int n = 0;
  for(;;) {
    shake128_squeezeblocks(out, 1, &st);
    for(unsigned p=0; p+3<=SHAKE128_RATE && n<FS_SLOTS; p+=3) {
      uint32_t x = ((uint32_t)out[p] | (uint32_t)out[p+1]<<8 | (uint32_t)out[p+2]<<16) & (FS_N-1);
      int dup = 0;
      for(int k=0;k<n;k++) dup |= (idx[k]==x);
      if(!dup) idx[n++] = x;
    }
    if(n==FS_SLOTS) return;
  }
}

/* deterministic encryption from (m, coins): u, slots, four v */
static void enc_det(uint8_t *ct, const fs_pub *pub, const polyvec *at, const uint8_t m[32], const uint8_t coins[32]) {
  polyvec sp, ep, b, t; poly e2[FS_SLOTS], k, v, d0, d1;
  uint32_t idx[FS_SLOTS];
  poly_getnoise_eta1_4x(sp.vec+0, sp.vec+1, sp.vec+2, ep.vec+0, coins, 0, 1, 2, 3);
  poly_getnoise_eta1_4x(ep.vec+1, ep.vec+2, e2+0, e2+1, coins, 4, 5, 6, 7);
  poly_getnoise_eta1_4x(e2+2, e2+3, &d0, &d1, coins, 8, 9, 10, 11);
  polyvec_ntt(&sp);
  for(int i=0;i<KYBER_K;i++) polyvec_basemul_acc_montgomery(&b.vec[i], &at[i], &sp);
  polyvec_invntt_tomont(&b);
  polyvec_add(&b, &b, &ep);
  polyvec_reduce(&b);
  polyvec_compress(ct, &b);
  fs_slots(idx, ct, pub->h);
  for(int j=0;j<FS_SLOTS;j++) {
    const uint8_t *p = pub->pool + (size_t)idx[j]*FS_TBYTES;
    for(unsigned o=0;o<FS_TBYTES;o+=64) __builtin_prefetch(p+o);
  }
  poly_frommsg(&k, m);
  for(int j=0;j<FS_SLOTS;j++) {
    polyvec_frombytes(&t, pub->pool + (size_t)idx[j]*FS_TBYTES);
    polyvec_basemul_acc_montgomery(&v, &t, &sp);
    poly_invntt_tomont(&v);
    poly_add(&v, &v, e2+j);
    poly_add(&v, &v, &k);
    poly_reduce(&v);
    poly_compress(ct + FS_UBYTES + j*FS_VBYTES, &v);
  }
}

static void G(uint8_t K[32], uint8_t coins[32], const uint8_t m[32], const uint8_t h[32]) {
  uint8_t in[64], out[64];
  memcpy(in, m, 32); memcpy(in+32, h, 32);
  hash_g(out, in, 64);
  memcpy(K, out, 32); memcpy(coins, out+32, 32);
}

void fs_enc_core(uint8_t *ct, uint8_t K[32], const fs_pub *pub, const uint8_t m[32], int regen_at) {
  uint8_t coins[32];
  G(K, coins, m, pub->h);
  if(regen_at) { polyvec at[KYBER_K]; gen_matrix(at, pub->rho, 1); enc_det(ct, pub, at, m, coins); }
  else enc_det(ct, pub, pub->at, m, coins);
}

int fs_dec(uint8_t K[32], const uint8_t *ct, const fs_pub *pub, fs_sec *sec) {
  uint32_t idx[FS_SLOTS];
  uint8_t m[32], coins[32], Kc[32], cmp[FS_CTBUF];
  polyvec b, s; poly v, mp, d;
  int j;
  fs_slots(idx, ct, pub->h);
  for(j=0;j<FS_SLOTS;j++) if(sec->alive[idx[j]]) break;
  if(j==FS_SLOTS) return -1;                              /* all four slots spent */
  derive_s(&s, &d, sec->seeds + (size_t)idx[j]*32);
  polyvec_decompress(&b, ct);
  poly_decompress(&v, ct + FS_UBYTES + j*FS_VBYTES);
  polyvec_ntt(&b);
  polyvec_basemul_acc_montgomery(&mp, &s, &b);
  poly_invntt_tomont(&mp);
  poly_sub(&mp, &v, &mp);
  poly_reduce(&mp);
  poly_tomsg(m, &mp);
  G(Kc, coins, m, pub->h);
  enc_det(cmp, pub, pub->at, m, coins);
  if(memcmp(cmp, ct, FS_CTBYTES) != 0) return -1;         /* reject: nothing erased */
  memcpy(K, Kc, 32);
  for(j=0;j<FS_SLOTS;j++) {                               /* erase only after successful validation */
    volatile uint8_t *p = sec->seeds + (size_t)idx[j]*32;
    for(int k=0;k<32;k++) p[k] = 0;
    sec->alive[idx[j]] = 0;
  }
  return 0;
}

/* Single-key baseline with the same precomputation as the four-slot sender (cached A^T and key digest). */
void base_enc_pre(uint8_t *ct, uint8_t K[32], const fs_pub *pub, const uint8_t *tb, const uint8_t m[32]) {
  uint8_t coins[32];
  polyvec sp, ep, b, t; poly epp, k, v, d0;
  G(K, coins, m, pub->h);
  poly_getnoise_eta1_4x(sp.vec+0, sp.vec+1, sp.vec+2, ep.vec+0, coins, 0, 1, 2, 3);
  poly_getnoise_eta1_4x(ep.vec+1, ep.vec+2, &epp, &d0, coins, 4, 5, 6, 7);
  polyvec_ntt(&sp);
  for(int i=0;i<KYBER_K;i++) polyvec_basemul_acc_montgomery(&b.vec[i], &pub->at[i], &sp);
  polyvec_frombytes(&t, tb);
  polyvec_basemul_acc_montgomery(&v, &t, &sp);
  polyvec_invntt_tomont(&b); poly_invntt_tomont(&v);
  polyvec_add(&b, &b, &ep);
  poly_frommsg(&k, m);
  poly_add(&v, &v, &epp); poly_add(&v, &v, &k);
  polyvec_reduce(&b); poly_reduce(&v);
  polyvec_compress(ct, &b);
  poly_compress(ct + FS_UBYTES, &v);
}

/* ---------------- burn-on-attempt variant: no re-encryption, confirmation tag ---------------- */
/* slots and a 32-byte digest of (h, u) from one SHAKE128 pass */
static void burn_slots(uint32_t idx[FS_SLOTS], uint8_t du[32], const uint8_t *u, const uint8_t h[32]) {
  uint8_t in[1+32+FS_UBYTES], out[SHAKE128_RATE];
  keccak_state st;
  in[0] = 0x42; memcpy(in+1, h, 32); memcpy(in+33, u, FS_UBYTES);
  shake128_absorb_once(&st, in, sizeof in);
  shake128_squeezeblocks(out, 1, &st);
  memcpy(du, out, 32);
  int n = 0; unsigned p = 32;
  for(;;) {
    for(; p+3<=SHAKE128_RATE && n<FS_SLOTS; p+=3) {
      uint32_t x = ((uint32_t)out[p] | (uint32_t)out[p+1]<<8 | (uint32_t)out[p+2]<<16) & (FS_N-1);
      int dup = 0;
      for(int k=0;k<n;k++) dup |= (idx[k]==x);
      if(!dup) idx[n++] = x;
    }
    if(n==FS_SLOTS) return;
    shake128_squeezeblocks(out, 1, &st); p = 0;
  }
}
/* dc = SHAKE128(0x43 || du || v1..v4): binds the whole ciphertext body */
static void burn_bind(uint8_t dc[32], const uint8_t du[32], const uint8_t *v) {
  uint8_t in[1+32+FS_SLOTS*FS_VBYTES];
  in[0] = 0x43; memcpy(in+1, du, 32); memcpy(in+33, v, FS_SLOTS*FS_VBYTES);
  shake128(dc, 32, in, sizeof in);
}
/* (K, tag) = SHA3-512(m || dc) */
static void burn_kt(uint8_t K[32], uint8_t tag[32], const uint8_t m[32], const uint8_t dc[32]) {
  uint8_t in[64], out[64];
  memcpy(in, m, 32); memcpy(in+32, dc, 32);
  hash_g(out, in, 64);
  memcpy(K, out, 32); memcpy(tag, out+32, 32);
}
/* ct = u || v1..v4 || tag (FS_CTBYTES + 32). coins are fresh randomness, not derived from m. */
void burn_enc(uint8_t *ct, uint8_t K[32], const fs_pub *pub, const uint8_t m[32], const uint8_t coins[32]) {
  polyvec sp, ep, b, t; poly e2[FS_SLOTS], k, v, d0, d1;
  uint32_t idx[FS_SLOTS]; uint8_t du[32], dc[32];
  poly_getnoise_eta1_4x(sp.vec+0, sp.vec+1, sp.vec+2, ep.vec+0, coins, 0, 1, 2, 3);
  poly_getnoise_eta1_4x(ep.vec+1, ep.vec+2, e2+0, e2+1, coins, 4, 5, 6, 7);
  poly_getnoise_eta1_4x(e2+2, e2+3, &d0, &d1, coins, 8, 9, 10, 11);
  polyvec_ntt(&sp);
  for(int i=0;i<KYBER_K;i++) polyvec_basemul_acc_montgomery(&b.vec[i], &pub->at[i], &sp);
  polyvec_invntt_tomont(&b);
  polyvec_add(&b, &b, &ep);
  polyvec_reduce(&b);
  polyvec_compress(ct, &b);
  burn_slots(idx, du, ct, pub->h);
  for(int j=0;j<FS_SLOTS;j++) {
    const uint8_t *p = pub->pool + (size_t)idx[j]*FS_TBYTES;
    for(unsigned o=0;o<FS_TBYTES;o+=64) __builtin_prefetch(p+o);
  }
  poly_frommsg(&k, m);
  for(int j=0;j<FS_SLOTS;j++) {
    polyvec_frombytes(&t, pub->pool + (size_t)idx[j]*FS_TBYTES);
    polyvec_basemul_acc_montgomery(&v, &t, &sp);
    poly_invntt_tomont(&v);
    poly_add(&v, &v, e2+j);
    poly_add(&v, &v, &k);
    poly_reduce(&v);
    poly_compress(ct + FS_UBYTES + j*FS_VBYTES, &v);
  }
  burn_bind(dc, du, ct + FS_UBYTES);
  burn_kt(K, ct + FS_CTBYTES, m, dc);
}
/* Tries surviving slots in order until the tag matches; ALWAYS erases all four slots. 0 accept, -1 reject. */
int burn_dec(uint8_t K[32], const uint8_t *ct, const fs_pub *pub, fs_sec *sec) {
  uint32_t idx[FS_SLOTS];
  uint8_t m[32], du[32], dc[32], Kc[32], tag[32];
  polyvec b, s; poly v, mp, d;
  int j, ok = -1, ntt_done = 0;
  burn_slots(idx, du, ct, pub->h);
  burn_bind(dc, du, ct + FS_UBYTES);
  for(j=0;j<FS_SLOTS && ok;j++) {
    if(!sec->alive[idx[j]]) continue;
    if(!ntt_done) { polyvec_decompress(&b, ct); polyvec_ntt(&b); ntt_done = 1; }
    derive_s(&s, &d, sec->seeds + (size_t)idx[j]*32);
    poly_decompress(&v, ct + FS_UBYTES + j*FS_VBYTES);
    polyvec_basemul_acc_montgomery(&mp, &s, &b);
    poly_invntt_tomont(&mp);
    poly_sub(&mp, &v, &mp);
    poly_reduce(&mp);
    poly_tomsg(m, &mp);
    burn_kt(Kc, tag, m, dc);
    if(memcmp(tag, ct + FS_CTBYTES, 32) == 0) { memcpy(K, Kc, 32); ok = 0; }
  }
  for(j=0;j<FS_SLOTS;j++) {
    volatile uint8_t *p = sec->seeds + (size_t)idx[j]*32;
    for(int k=0;k<32;k++) p[k] = 0;
    sec->alive[idx[j]] = 0;
  }
  return ok;
}
void burn_slots_pub(uint32_t idx[FS_SLOTS], const uint8_t *u, const uint8_t h[32]) { uint8_t du[32]; burn_slots(idx, du, u, h); }
