/* Keystream cost for matrix expansion: bytes needed ~ coeffs*1.5/0.8127 (12-bit rejection mod 3329). */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <x86intrin.h>
#include <openssl/evp.h>
#include <oqs/oqs.h>
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
#define R 3001
static uint64_t t[R]; static uint8_t key[32], iv[16], zero[70000], buf[70000];
int main(void){ EVP_CIPHER_CTX*c=EVP_CIPHER_CTX_new(); int outl; int ns[4]={2304,4608,9216,18432};
 for(int k=0;k<4;k++){ int nb=(int)(ns[k]*1.5/0.8127)+16;
  for(int i=0;i<R;i++){ uint64_t t0=__rdtsc(); EVP_EncryptInit_ex(c,EVP_aes_256_ctr(),NULL,key,iv); EVP_EncryptUpdate(c,buf,&outl,zero,nb); t[i]=__rdtsc()-t0;} qsort(t,R,8,cmp); uint64_t a=t[R/2];
  for(int i=0;i<R;i++){ uint64_t t0=__rdtsc(); OQS_SHA3_shake128(buf,nb,key,34); t[i]=__rdtsc()-t0;} qsort(t,R,8,cmp);
  printf("%5d coeffs, %5d bytes: AES-256-CTR %6lu  SHAKE128 (single stream) %6lu cycles\n", ns[k], nb, (unsigned long)a, (unsigned long)t[R/2]); }
 return 0; }
