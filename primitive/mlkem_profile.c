/* Per-operation cycle profile of liboqs ML-KEM-768 (mlkem-native AVX2) internals. Median, rdtsc, pinned core. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <x86intrin.h>
#include <oqs/oqs.h>
#define P(x) PQCP_MLKEM_NATIVE_MLKEM768_X86_64_##x
typedef struct { int16_t c[256]; } __attribute__((aligned(32))) poly;
typedef struct { poly v[3]; } __attribute__((aligned(32))) pvec;
typedef struct { pvec r[3]; } __attribute__((aligned(32))) pmat;
typedef struct { int16_t c[3][128]; } __attribute__((aligned(32))) pcache;
void P(gen_matrix)(pmat*, const uint8_t*, int);
void P(polyvec_ntt)(pvec*); void P(polyvec_invntt_tomont)(pvec*); void P(poly_invntt_tomont)(poly*);
void P(polyvec_mulcache_compute)(pcache*, const pvec*);
void P(polyvec_basemul_acc_montgomery_cached)(poly*, const pvec*, const pvec*, const pcache*);
void P(poly_getnoise_eta1_4x)(poly*,poly*,poly*,poly*,const uint8_t*,uint8_t,uint8_t,uint8_t,uint8_t);
int P(indcpa_enc)(uint8_t*, const uint8_t*, const uint8_t*, const uint8_t*);
int P(indcpa_dec)(uint8_t*, const uint8_t*, const uint8_t*);
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
#define R 5001
static uint64_t t[R];
#define BENCH(name, code) do{ for(int i=0;i<R;i++){ uint64_t t0_=__rdtsc(); code; t[i]=__rdtsc()-t0_;} qsort(t,R,8,cmp); printf("%-52s %8lu\n", name, (unsigned long)t[R/2]); }while(0)
int main(void){
  static pmat A; static pvec s, b; static pcache mc; static poly r, n0,n1,n2,n3;
  uint8_t pk[1184], sk[2400], ct[1088], ss[32], seed[32], m[32], h[64], buf[1184];
  OQS_randombytes(seed,32); OQS_randombytes(m,32);
  BENCH("KEM keygen", OQS_KEM_ml_kem_768_keypair(pk,sk));
  BENCH("KEM encaps", OQS_KEM_ml_kem_768_encaps(ct,ss,pk));
  BENCH("KEM decaps", OQS_KEM_ml_kem_768_decaps(ss,ct,sk));
  BENCH("PKE encrypt", P(indcpa_enc)(ct,m,pk,seed));
  BENCH("PKE decrypt", P(indcpa_dec)(m,ct,sk));
  BENCH("  generate matrix A (9 polys, SHAKE128+reject)", P(gen_matrix)(&A,seed,1));
  BENCH("  sample 4 noise polys (SHAKE256 x4 + CBD)", P(poly_getnoise_eta1_4x)(&n0,&n1,&n2,&n3,seed,0,1,2,3));
  s.v[0]=n0; s.v[1]=n1; s.v[2]=n2; b=A.r[0];
  BENCH("  forward NTT of 3 polys", (s.v[0]=n0,s.v[1]=n1,s.v[2]=n2,P(polyvec_ntt)(&s)));
  BENCH("  mulcache for 3 polys", P(polyvec_mulcache_compute)(&mc,&s));
  BENCH("  one row: inner product of 3 poly pairs", P(polyvec_basemul_acc_montgomery_cached)(&r,&A.r[0],&s,&mc));
  BENCH("  inverse NTT of 1 poly", P(poly_invntt_tomont)(&r));
  BENCH("  SHA3-256 of public key (1184 B)", OQS_SHA3_sha3_256(h,pk,1184));
  BENCH("  SHA3-512 of 64 B", OQS_SHA3_sha3_512(h,pk,64));
  BENCH("  SHAKE256 of 1120 B (reject key)", OQS_SHA3_shake256(h,32,pk,1120));
  BENCH("  randombytes 32 B", OQS_randombytes(buf,32));
  return 0; }
