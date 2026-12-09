/* Dual-family KEM: ML-KEM-768 + Classic McEliece, joined by a ciphertext-binding hash combiner.
   K = SHA3-256(label || H(suite) || k_lattice || k_code || ct_lattice || ct_code || H(pk_lattice) || H(pk_code)) */
#include <oqs/oqs.h>
#include <oqs/sha3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <x86intrin.h>

typedef struct {
	OQS_KEM *a, *b;
	uint8_t *pka, *pkb, *ska, *skb;
	uint8_t pkh[64];
	uint8_t suite[32]; /* hash of the suite identifier, bound into every key */
} dual_t;

static const uint8_t LABEL[16] = "dualkem-v1-combo";

static int combine(const dual_t *d, const uint8_t *ka, const uint8_t *kb, const uint8_t *ct, uint8_t *key) {
	size_t ctlen = d->a->length_ciphertext + d->b->length_ciphertext;
	size_t n = sizeof LABEL + d->a->length_shared_secret + d->b->length_shared_secret + ctlen + sizeof d->pkh + sizeof d->suite;
	uint8_t buf[4096], *p = buf;
	if (n > sizeof buf) return -1;
	memcpy(p, LABEL, sizeof LABEL); p += sizeof LABEL;
	memcpy(p, d->suite, sizeof d->suite); p += sizeof d->suite;
	memcpy(p, ka, d->a->length_shared_secret); p += d->a->length_shared_secret;
	memcpy(p, kb, d->b->length_shared_secret); p += d->b->length_shared_secret;
	memcpy(p, ct, ctlen); p += ctlen;
	memcpy(p, d->pkh, sizeof d->pkh);
	OQS_SHA3_sha3_256(key, buf, n);
	OQS_MEM_cleanse(buf, n);
	return 0;
}

static int dual_keygen(dual_t *d) {
	if (OQS_KEM_keypair(d->a, d->pka, d->ska) != OQS_SUCCESS) return -1;
	if (OQS_KEM_keypair(d->b, d->pkb, d->skb) != OQS_SUCCESS) return -1;
	OQS_SHA3_sha3_256(d->pkh, d->pka, d->a->length_public_key);
	OQS_SHA3_sha3_256(d->pkh + 32, d->pkb, d->b->length_public_key);
	return 0;
}

static int dual_encaps(const dual_t *d, uint8_t *ct, uint8_t *key) {
	uint8_t ka[64], kb[64];
	if (OQS_KEM_encaps(d->a, ct, ka, d->pka) != OQS_SUCCESS) return -1;
	if (OQS_KEM_encaps(d->b, ct + d->a->length_ciphertext, kb, d->pkb) != OQS_SUCCESS) return -1;
	int r = combine(d, ka, kb, ct, key);
	OQS_MEM_cleanse(ka, sizeof ka); OQS_MEM_cleanse(kb, sizeof kb);
	return r;
}

static int dual_decaps(const dual_t *d, const uint8_t *ct, uint8_t *key) {
	uint8_t ka[64], kb[64];
	if (OQS_KEM_decaps(d->a, ka, ct, d->ska) != OQS_SUCCESS) return -1;
	if (OQS_KEM_decaps(d->b, kb, ct + d->a->length_ciphertext, d->skb) != OQS_SUCCESS) return -1;
	int r = combine(d, ka, kb, ct, key);
	OQS_MEM_cleanse(ka, sizeof ka); OQS_MEM_cleanse(kb, sizeof kb);
	return r;
}

static int cmp(const void *x, const void *y) { uint64_t a = *(const uint64_t *)x, b = *(const uint64_t *)y; return (a > b) - (a < b); }
static uint64_t median(uint64_t *t, int n) { qsort(t, n, sizeof *t, cmp); return t[n / 2]; }

int main(int argc, char **argv) {
	if (argc < 4) { fprintf(stderr, "usage: dualkem LATTICE_ALG CODE_ALG MANIFEST_VERSION [N]\n"); return 2; }
	const char *lat = argv[1], *code = argv[2], *ver = argv[3];
	int N = argc > 4 ? atoi(argv[4]) : 2000;
	dual_t d;
	d.a = OQS_KEM_new(lat);
	d.b = OQS_KEM_new(code);
	OQS_KEM *base = OQS_KEM_new(OQS_KEM_alg_ml_kem_768);
	if (!d.a || !d.b || !base) { fprintf(stderr, "algorithm unavailable\n"); return 1; }
	char id[256];
	int idlen = snprintf(id, sizeof id, "v%s|%s|%s", ver, lat, code);
	if (idlen < 0 || idlen >= (int)sizeof id) return 2;
	OQS_SHA3_sha3_256(d.suite, (const uint8_t *)id, idlen);
	uint8_t *bpk = malloc(base->length_public_key), *bsk = malloc(base->length_secret_key);
	OQS_KEM_keypair(base, bpk, bsk);
	d.pka = malloc(d.a->length_public_key); d.ska = malloc(d.a->length_secret_key);
	d.pkb = malloc(d.b->length_public_key); d.skb = malloc(d.b->length_secret_key);
	size_t ctlen = d.a->length_ciphertext + d.b->length_ciphertext;
	uint8_t *ct = malloc(ctlen), k1[32], k2[32], k3[32];
	uint64_t *te = malloc(N * sizeof *te), *td = malloc(N * sizeof *td), *tk = malloc(N * sizeof *tk), t0;

	t0 = __rdtsc(); if (dual_keygen(&d)) return 1; uint64_t tkg = __rdtsc() - t0;

	int bad = 0, tamper_ok = 0;
	for (int i = 0; i < N; i++) {
		t0 = __rdtsc(); dual_encaps(&d, ct, k1); te[i] = __rdtsc() - t0;
		t0 = __rdtsc(); dual_decaps(&d, ct, k2); td[i] = __rdtsc() - t0;
		bad += memcmp(k1, k2, 32) != 0;
		/* flip one bit, alternating between the two halves: key must change */
		size_t pos = (i & 1) ? d.a->length_ciphertext + (i % d.b->length_ciphertext) : (i % d.a->length_ciphertext);
		ct[pos] ^= 1; dual_decaps(&d, ct, k3); tamper_ok += memcmp(k1, k3, 32) != 0;
		uint8_t c2[2048], kk[32];
		t0 = __rdtsc(); OQS_KEM_encaps(base, c2, kk, bpk); tk[i] = __rdtsc() - t0;
	}
	printf("suite used: manifest version %s, %s + %s\n", ver, lat, code);
	printf("public key %zu B, ciphertext %zu B, secret key %zu B\n", d.a->length_public_key + d.b->length_public_key, ctlen, d.a->length_secret_key + d.b->length_secret_key);
	printf("keygen %llu cycles (single run)\n", (unsigned long long)tkg);
	uint64_t me = median(te, N), md = median(td, N), mk = median(tk, N);
	printf("encaps median %llu cycles, decaps median %llu cycles\n", (unsigned long long)me, (unsigned long long)md);
	printf("ML-KEM-768 encaps alone median %llu cycles -> ratio %.2fx\n", (unsigned long long)mk, (double)me / mk);
	printf("round trips: %d/%d agree; tampered ciphertexts rejected: %d/%d\n", N - bad, N, tamper_ok, N);
	return bad || tamper_ok != N;
}
