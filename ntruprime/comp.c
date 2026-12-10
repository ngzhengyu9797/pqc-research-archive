/* Component medians (rdtsc, pinned core) for p=857 subroutines. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <x86intrin.h>
#include "randombytes.h"
#include "crypto_core_multsntrup857.h"
#include "crypto_core_mult3sntrup857.h"
#include "crypto_core_invsntrup857.h"
#include "crypto_core_inv3sntrup857.h"
#include "crypto_sort_uint32.h"
#include "crypto_hash_sha512.h"
#include "crypto_encode_857x5167.h"
#include "crypto_decode_857x5167.h"
#include "crypto_encode_857x1723round.h"
#include "crypto_decode_857x1723.h"
#include "crypto_encode_857x3.h"
#include "crypto_decode_857x3.h"
#include "crypto_stream_aes256ctr.h"
#define R 10001
static uint64_t t[R];
static int cmp(const void*a,const void*b){uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return x<y?-1:x>y;}
#define BENCH(name,code) do{for(int i=0;i<R;i++){uint64_t t0_=__rdtsc();code;t[i]=__rdtsc()-t0_;}qsort(t,R,8,cmp);printf("%-34s %9lu\n",name,(unsigned long)t[R/2]);}while(0)
int main(void){
  static int16_t f[857],h[857],o[858]; static int8_t g[857],g3[858]; static uint32_t L[857]; static unsigned char buf[8192],hs[64],key[32],nonce[16];
  randombytes((unsigned char*)L,sizeof L);
  for(int i=0;i<857;i++){f[i]=(int16_t)(L[i]%5167)-2583; g[i]=(int8_t)((L[i]>>16)%3)-1;}
  BENCH("mult Rq (R/5167 x small)",crypto_core_multsntrup857((unsigned char*)h,(unsigned char*)f,(unsigned char*)g,0));
  BENCH("mult R3",crypto_core_mult3sntrup857((unsigned char*)g3,(unsigned char*)g,(unsigned char*)g,0));
  BENCH("inv R3 (1/g mod 3)",crypto_core_inv3sntrup857((unsigned char*)g3,(unsigned char*)g,0,0));
  BENCH("inv Rq (1/(3f) mod q)",crypto_core_invsntrup857((unsigned char*)o,(unsigned char*)g,0,0));
  BENCH("sort uint32 x857",crypto_sort_uint32(L,857));
  BENCH("randombytes 3428 B",randombytes(buf,3428));
  BENCH("AES-256-CTR 3428 B",crypto_stream_aes256ctr(buf,3428,nonce,key));
  BENCH("sha512 1323 B (pk)",crypto_hash_sha512(hs,buf,1323));
  BENCH("sha512 1185 B (ct)",crypto_hash_sha512(hs,buf,1185));
  BENCH("sha512 216 B",crypto_hash_sha512(hs,buf,216));
  BENCH("sha512 65 B",crypto_hash_sha512(hs,buf,65));
  BENCH("encode Rq 857x5167",crypto_encode_857x5167(buf,f));
  BENCH("decode Rq 857x5167",crypto_decode_857x5167(f,buf));
  BENCH("round+encode 857x1723",crypto_encode_857x1723round(buf,f));
  BENCH("decode rounded 857x1723",crypto_decode_857x1723(f,buf));
  return 0;}
