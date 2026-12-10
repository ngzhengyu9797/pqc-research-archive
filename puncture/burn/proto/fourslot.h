/* Research prototype of the four-slot pool KEM (FOUR_SLOT_PROOF.md section 0). NOT for production use:
   unreviewed security argument, not constant-time audited, no side-channel protection. */
#ifndef FOURSLOT_H
#define FOURSLOT_H
#include <stdint.h>
#include <stddef.h>
#include "params.h"
#include "polyvec.h"

#define FS_N 131072u            /* pool size */
#define FS_SLOTS 4
#define FS_TBYTES KYBER_POLYVECBYTES                 /* 1152 */
#define FS_UBYTES KYBER_POLYVECCOMPRESSEDBYTES       /* 960 */
#define FS_VBYTES KYBER_POLYCOMPRESSEDBYTES          /* 128 */
#define FS_CTBYTES (FS_UBYTES + FS_SLOTS*FS_VBYTES)  /* 1472 */
#define FS_CTBUF (FS_CTBYTES + 16)                   /* compress/decompress helpers touch a few bytes past the end */

typedef struct {            /* what a sender caches */
  uint8_t rho[32];
  uint8_t h[32];            /* SHA3-256(rho || pool) */
  uint8_t *pool;            /* FS_N * FS_TBYTES bytes */
  polyvec at[KYBER_K];      /* A^T expanded from rho (precomputed) */
} fs_pub;

typedef struct {            /* Bob's secret state: independent seeds only */
  uint8_t *seeds;           /* FS_N * 32 bytes; erased slots are zeroed */
  uint8_t *alive;           /* FS_N bytes, 1 = unspent */
} fs_sec;

void fs_expand_at(fs_pub *pub);
void fs_pool_gen(fs_pub *pub, fs_sec *sec);          /* generates rho, seeds, pool; does not hash */
void fs_pool_hash(fs_pub *pub);
void fs_slots(uint32_t idx[FS_SLOTS], const uint8_t *u, const uint8_t h[32]);
/* nslots/idx let the same core serve the single-key baseline; regen_at!=0 re-expands A^T from rho */
void fs_enc_core(uint8_t *ct, uint8_t K[32], const fs_pub *pub, const uint8_t m[32], int regen_at);
int  fs_dec(uint8_t K[32], const uint8_t *ct, const fs_pub *pub, fs_sec *sec);   /* 0 accept (and erase), -1 reject */
void base_enc_pre(uint8_t *ct, uint8_t K[32], const fs_pub *pub, const uint8_t *t, const uint8_t m[32]);

#define BURN_CTBYTES (FS_CTBYTES + 32)
void burn_enc(uint8_t *ct, uint8_t K[32], const fs_pub *pub, const uint8_t m[32], const uint8_t coins[32]);
int  burn_dec(uint8_t K[32], const uint8_t *ct, const fs_pub *pub, fs_sec *sec);
void burn_slots_pub(uint32_t idx[FS_SLOTS], const uint8_t *u, const uint8_t h[32]);
#endif
