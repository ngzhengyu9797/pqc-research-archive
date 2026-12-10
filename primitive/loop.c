#include <stdlib.h>
#include <string.h>
#include <oqs/oqs.h>
int main(int c,char**v){ OQS_KEM*k=OQS_KEM_new(v[1]); int mode=atoi(v[2]); long n=atol(v[3]);
 uint8_t*pk=malloc(k->length_public_key),*sk=malloc(k->length_secret_key),*ct=malloc(k->length_ciphertext),ss[64];
 OQS_KEM_keypair(k,pk,sk); OQS_KEM_encaps(k,ct,ss,pk);
 for(long i=0;i<n;i++){ if(mode==0)OQS_KEM_keypair(k,pk,sk); else if(mode==1)OQS_KEM_encaps(k,ct,ss,pk); else OQS_KEM_decaps(k,ss,ct,sk);} return 0;}
