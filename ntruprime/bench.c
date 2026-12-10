/* Same-core rdtsc medians: ML-KEM-768 (liboqs), sntrup857 (libntruprime), ntrulpr857 (SUPERCOP factored + libntruprime subroutines). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <x86intrin.h>
#include <oqs/oqs.h>
#include <ntruprime.h>
int lpr857_keypair(unsigned char *,unsigned char *);int lpr857_enc(unsigned char *,unsigned char *,const unsigned char *);int lpr857_dec(unsigned char *,const unsigned char *,const unsigned char *);
#define R 20001
static uint64_t t[R];
static int cmp(const void*a,const void*b){uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return x<y?-1:x>y;}
#define BENCH(name,code) do{for(int i=0;i<R;i++){uint64_t t0_=__rdtsc();code;t[i]=__rdtsc()-t0_;}qsort(t,R,8,cmp);printf("%-28s med %9lu  q1 %9lu  q3 %9lu\n",name,(unsigned long)t[R/2],(unsigned long)t[R/4],(unsigned long)t[3*R/4]);}while(0)
int main(void){
  static unsigned char pk[4096],sk[8192],ct[4096],k1[64],k2[64];
  OQS_KEM*m=OQS_KEM_new("ML-KEM-768");
  BENCH("mlkem768 keygen",OQS_KEM_keypair(m,pk,sk));
  BENCH("mlkem768 encaps",OQS_KEM_encaps(m,ct,k1,pk));
  BENCH("mlkem768 decaps",OQS_KEM_decaps(m,k2,ct,sk));
  if(memcmp(k1,k2,32))puts("MLKEM MISMATCH");
  BENCH("sntrup857 keygen",sntrup857_keypair(pk,sk));
  BENCH("sntrup857 encaps",sntrup857_enc(ct,k1,pk));
  BENCH("sntrup857 decaps",sntrup857_dec(k2,ct,sk));
  if(memcmp(k1,k2,32))puts("SNTRUP857 MISMATCH");
  BENCH("sntrup761 keygen",sntrup761_keypair(pk,sk));
  BENCH("sntrup761 encaps",sntrup761_enc(ct,k1,pk));
  BENCH("sntrup761 decaps",sntrup761_dec(k2,ct,sk));
  if(memcmp(k1,k2,32))puts("SNTRUP761 MISMATCH");
  BENCH("ntrulpr857 keygen",lpr857_keypair(pk,sk));
  BENCH("ntrulpr857 encaps",lpr857_enc(ct,k1,pk));
  BENCH("ntrulpr857 decaps",lpr857_dec(k2,ct,sk));
  if(memcmp(k1,k2,32))puts("NTRULPR857 MISMATCH");
  ct[5]^=1; lpr857_dec(k2,ct,sk); if(!memcmp(k1,k2,32))puts("NTRULPR857 REJECT FAIL");
  return 0;}
