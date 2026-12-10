/* Per-operation cycle profile of liboqs HQC-3 (AVX2) internals. Median of N runs, rdtsc. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <immintrin.h>
#include <x86intrin.h>
#include <oqs/oqs.h>
#define P(x) PQCHQC_HQC3_AVX256_##x
#define N 35851
#define W256 143
#define NB 4482
#define N1N2B 4480
typedef struct { uint64_t opaque[64]; } ctx_t; /* oversize stand-in for shake256 inc ctx */
void P(xof_init)(void*, const uint8_t*, uint32_t); void P(xof_get_bytes)(void*, uint8_t*, uint32_t); void P(xof_ctx_release)(void*);
void P(vect_generate_random_support2)(void*, uint32_t*, uint16_t);
void P(vect_generate_random_support1)(void*, uint32_t*, uint16_t);
void P(vect_write_support_to_vector)(__m256i*, uint32_t*, uint16_t);
void P(vect_set_random)(void*, uint64_t*);
void P(vect_mul)(__m256i*, const __m256i*, const __m256i*);
void P(code_encode)(uint64_t*, const uint64_t*); void P(code_decode)(uint64_t*, const uint64_t*);
void P(hash_h)(uint8_t*, const uint8_t*); void P(hash_g)(uint8_t*, const uint8_t*, const uint8_t*, const uint8_t*);
void P(hash_j)(uint8_t*, const uint8_t*, const uint8_t*, const uint64_t*, const uint64_t*, const uint8_t*);
void P(hqc_pke_keygen)(uint8_t*, uint8_t*, uint8_t*);
void P(hqc_pke_encrypt)(uint64_t*, uint64_t*, const uint8_t*, const uint64_t*, const uint8_t*);
uint8_t P(hqc_pke_decrypt)(uint64_t*, const uint8_t*, const uint64_t*, const uint64_t*);
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
#define R 2001
static uint64_t t[R];
#define BENCH(name, code) do{ for(int i=0;i<R;i++){ uint64_t t0_=__rdtsc(); code; t[i]=__rdtsc()-t0_;} qsort(t,R,8,cmp); printf("%-44s %9lu\n", name, (unsigned long)t[R/2]); }while(0)
int main(void){
  static __m256i a[W256+8], b[W256+8], c[2*W256+16]; static uint64_t u[600], v[600], m[8], m2[8], cw[600];
  static uint8_t ek[4600], dk[64], seed[64], hh[64], kt[128], salt[16], sig[32]; uint32_t sup[128]; ctx_t x;
  OQS_randombytes(seed,64); OQS_randombytes((uint8_t*)m,24);
  uint8_t pk[OQS_KEM_hqc_3_length_public_key], sk[OQS_KEM_hqc_3_length_secret_key], ct[OQS_KEM_hqc_3_length_ciphertext], ss[64];
  BENCH("KEM keygen", OQS_KEM_hqc_3_keypair(pk,sk));
  BENCH("KEM encaps", OQS_KEM_hqc_3_encaps(ct,ss,pk));
  BENCH("KEM decaps", OQS_KEM_hqc_3_decaps(ss,ct,sk));
  BENCH("PKE keygen", P(hqc_pke_keygen)(ek,dk,seed));
  BENCH("PKE encrypt", P(hqc_pke_encrypt)(u,v,ek,m,seed));
  BENCH("PKE decrypt", P(hqc_pke_decrypt)(m2,dk,u,v));
  printf("decrypt ok: %d\n", memcmp(m,m2,24)==0);
  P(xof_init)(&x,seed,32);
  BENCH("  sample support (w=114)", P(vect_generate_random_support2)(&x,sup,114));
  BENCH("  sample support keygen (w=101)", P(vect_generate_random_support1)(&x,sup,101));
  memset(a,0,sizeof a);
  BENCH("  write support to dense vector (w=114)", P(vect_write_support_to_vector)(a,sup,114));
  BENCH("  expand h from seed (SHAKE256, 4482 B)", (P(xof_init)(&x,seed,32), P(vect_set_random)(&x,(uint64_t*)b), P(xof_ctx_release)(&x)));
  BENCH("  polynomial multiplication (dense)", P(vect_mul)(c,a,b));
  BENCH("  code encode (RS+RM)", P(code_encode)(cw,m));
  BENCH("  code decode (RM+RS)", P(code_decode)(m2,cw));
  BENCH("  hash H(ek) (SHA3-256, 4514 B)", P(hash_h)(hh,pk));
  BENCH("  hash G (SHA3-512)", P(hash_g)(kt,hh,(uint8_t*)m,salt));
  BENCH("  hash J (SHA3-256 over ct)", P(hash_j)(ss,hh,sig,u,v,salt));
  return 0;
}
