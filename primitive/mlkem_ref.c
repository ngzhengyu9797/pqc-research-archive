#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <x86intrin.h>
#include <oqs/oqs.h>
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
#define R 5001
static uint64_t t[R];
#define BENCH(name, code) do{ for(int i=0;i<R;i++){ uint64_t t0_=__rdtsc(); code; t[i]=__rdtsc()-t0_;} qsort(t,R,8,cmp); printf("%-30s %9lu\n", name, (unsigned long)t[R/2]); }while(0)
int main(void){ uint8_t pk[2000],sk[4000],ct[2000],ss[32];
 BENCH("ML-KEM-768 keygen",OQS_KEM_ml_kem_768_keypair(pk,sk));
 BENCH("ML-KEM-768 encaps",OQS_KEM_ml_kem_768_encaps(ct,ss,pk));
 BENCH("ML-KEM-768 decaps",OQS_KEM_ml_kem_768_decaps(ss,ct,sk)); return 0;}
