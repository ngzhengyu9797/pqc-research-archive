/* Measures the "amortized hedge" idea: pay Classic McEliece once to set a hedge secret h,
   then per message do ML-KEM-768 only and mix h in:
   K = SHA3-256(label || h || k_lattice || ct || H(pk)),  h <- SHA3-256(label2 || h || K). */
#include <oqs/oqs.h>
#include <oqs/sha3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <x86intrin.h>

static int cmp(const void *x, const void *y) { uint64_t a = *(const uint64_t *)x, b = *(const uint64_t *)y; return (a > b) - (a < b); }

#ifdef LEAN
/* lean variant: (K, h') = SHAKE256(label || h || k_lattice || H(pk)), one Keccak call; ct is bound only through ML-KEM itself */
static void step(uint8_t *h, const uint8_t *k, const uint8_t *ct, size_t ctlen, const uint8_t *pkh, uint8_t *key) {
	uint8_t buf[112], out[64];
	(void)ct; (void)ctlen;
	memcpy(buf, "hedge-v0-lean-kh", 16); memcpy(buf + 16, h, 32); memcpy(buf + 48, k, 32); memcpy(buf + 80, pkh, 32);
	OQS_SHA3_shake256(out, 64, buf, 112);
	memcpy(key, out, 32); memcpy(h, out + 32, 32);
}
#else
static void step(uint8_t *h, const uint8_t *k, const uint8_t *ct, size_t ctlen, const uint8_t *pkh, uint8_t *key) {
	uint8_t buf[2048], *p = buf;
	memcpy(p, "hedge-v0-message", 16); p += 16;
	memcpy(p, h, 32); p += 32; memcpy(p, k, 32); p += 32;
	memcpy(p, ct, ctlen); p += ctlen; memcpy(p, pkh, 32); p += 32;
	OQS_SHA3_sha3_256(key, buf, p - buf);
	memcpy(buf, "hedge-v0-ratchet", 16); memcpy(buf + 16, h, 32); memcpy(buf + 48, key, 32);
	OQS_SHA3_sha3_256(h, buf, 80);
}

#endif

int main(void) {
	enum { N = 20000 };
	OQS_KEM *a = OQS_KEM_new(OQS_KEM_alg_ml_kem_768), *b = OQS_KEM_new(OQS_KEM_alg_classic_mceliece_460896f);
	if (!a || !b) return 1;
	uint8_t *pka = malloc(a->length_public_key), *ska = malloc(a->length_secret_key);
	uint8_t *pkb = malloc(b->length_public_key), *skb = malloc(b->length_secret_key);
	uint8_t ct[2048], ctb[512], k[32], k2[32], hs[32], hr[32], Ks[32], Kr[32], pkh[32];
	static uint64_t te[N], tp[N];
	OQS_KEM_keypair(a, pka, ska); OQS_KEM_keypair(b, pkb, skb);
	OQS_SHA3_sha3_256(pkh, pka, a->length_public_key);
	uint64_t t0 = __rdtsc();
	OQS_KEM_encaps(b, ctb, hs, pkb);
	uint64_t setup = __rdtsc() - t0;
	OQS_KEM_decaps(b, hr, ctb, skb);
	int bad = 0;
	for (int i = 0; i < N; i++) {
		t0 = __rdtsc(); OQS_KEM_encaps(a, ct, k, pka); step(hs, k, ct, a->length_ciphertext, pkh, Ks); te[i] = __rdtsc() - t0;
		OQS_KEM_decaps(a, k2, ct, ska); step(hr, k2, ct, a->length_ciphertext, pkh, Kr);
		bad += memcmp(Ks, Kr, 32) != 0;
		t0 = __rdtsc(); OQS_KEM_encaps(a, ct, k, pka); tp[i] = __rdtsc() - t0;
	}
	qsort(te, N, sizeof *te, cmp); qsort(tp, N, sizeof *tp, cmp);
	printf("one-time McEliece-460896f hedge setup (sender): %llu cycles, %zu B ciphertext\n", (unsigned long long)setup, b->length_ciphertext);
	printf("per message: hedged %llu cycles, plain ML-KEM-768 %llu cycles, ratio %.2fx, ciphertext %zu B\n",
	       (unsigned long long)te[N / 2], (unsigned long long)tp[N / 2], (double)te[N / 2] / tp[N / 2], a->length_ciphertext);
	printf("keys agree: %d/%d\n", N - bad, N);
	return bad != 0;
}
