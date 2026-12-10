#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <x86intrin.h>
#include <randombytes.h>
#define R 20001
static uint64_t t[R];
static int cmp(const void*a,const void*b){uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return x<y?-1:x>y;}
int main(void){static unsigned char b[8192];int sz[]={32,128,3428};for(int j=0;j<3;j++){for(int i=0;i<R;i++){uint64_t a=__rdtsc();randombytes(b,sz[j]);t[i]=__rdtsc()-a;}qsort(t,R,8,cmp);printf("randombytes %d: %lu\n",sz[j],(unsigned long)t[R/2]);}return 0;}
