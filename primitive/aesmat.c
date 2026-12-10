/* Cost of generating N^2/n uniform coefficients mod 3329 with AES-256-CTR + rejection (scalar), vs SHAKE128 gen_matrix. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <x86intrin.h>
#include <openssl/evp.h>
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
#define R 3001
static uint64_t t[R];
static EVP_CIPHER_CTX*c; static uint8_t key[32], iv[16], zero[40000], buf[40000]; static int16_t out[20000];
static int gen(int ncoef){ int outl, got=0; size_t need=(size_t)(ncoef*3/2*1.26); need=(need+2)/3*3;
  EVP_EncryptInit_ex(c,EVP_aes_256_ctr(),NULL,key,iv); EVP_EncryptUpdate(c,buf,&outl,zero,need);
  for(size_t i=0;i+3<=need && got<ncoef;i+=3){ uint16_t a=buf[i]|((buf[i+1]&15)<<8), b=(buf[i+1]>>4)|(buf[i+2]<<4);
    out[got]=a; got+=(a<3329); if(got<ncoef){ out[got]=b; got+=(b<3329);} }
  return got; }
int main(void){ c=EVP_CIPHER_CTX_new(); int ns[4]={2304,4608,9216,18432};
  for(int k=0;k<4;k++){ int g=0; for(int i=0;i<R;i++){ uint64_t t0=__rdtsc(); g=gen(ns[k]); t[i]=__rdtsc()-t0;} qsort(t,R,8,cmp);
    printf("AES-256-CTR + rejection, %5d coefficients: %7lu cycles (got %d)\n", ns[k], (unsigned long)t[R/2], g);} return 0; }
