/* Checks the two-witness implication used in FOUR_SLOT_PROOF.md section 3b (Lemma F4):
   with the SAME coins, u and the slots do not depend on the message, and coefficient k of every v_j
   equals coefficient k of the encryption of 0^256 (if m_k = 0) or 1^256 (if m_k = 1). */
#include <stdio.h>
#include <stdlib.h>
#include "fourslot.c"
int main(void) {
  fs_pub pub; fs_sec sec;
  pub.pool = malloc((size_t)FS_N*FS_TBYTES); sec.seeds = malloc((size_t)FS_N*32); sec.alive = malloc(FS_N);
  fs_pool_gen(&pub, &sec); fs_pool_hash(&pub);
  uint8_t m[32], coins[32], z[32], o[32], cm[FS_CTBUF], c0[FS_CTBUF], c1[FS_CTBUF];
  memset(z, 0, 32); memset(o, 0xff, 32);
  long bad = 0, n = 20000, both = 0;
  for(long t=0;t<n;t++) {
    randombytes(m, 32); randombytes(coins, 32);
    enc_det(cm, &pub, pub.at, m, coins); enc_det(c0, &pub, pub.at, z, coins); enc_det(c1, &pub, pub.at, o, coins);
    if(memcmp(cm, c0, FS_UBYTES) || memcmp(cm, c1, FS_UBYTES)) bad++;
    for(int j=0;j<FS_SLOTS;j++) for(int k=0;k<256;k++) {
      int bit = (m[k>>3]>>(k&7))&1;
      const uint8_t *w = bit ? c1 : c0;
      size_t off = FS_UBYTES + j*FS_VBYTES + (k>>1);
      int a = (cm[off]>>(4*(k&1)))&15, b = (w[off]>>(4*(k&1)))&15;
      if(a != b) bad++;
      both++;
    }
  }
  printf("trials %ld, coefficient comparisons %ld, mismatches %ld\n", n, both, bad);
  return bad != 0;
}
