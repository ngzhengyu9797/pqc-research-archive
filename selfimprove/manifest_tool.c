/* Signs and verifies parameter manifests with a hash-based signature (SLH-DSA),
   so the update channel does not depend on the lattice or code assumptions it manages. */
#include <oqs/oqs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ALG "SLH_DSA_PURE_SHAKE_192S"

static uint8_t *slurp(const char *path, size_t *len) {
	FILE *f = fopen(path, "rb");
	if (!f) { fprintf(stderr, "cannot read %s\n", path); exit(2); }
	fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
	uint8_t *b = malloc(n ? n : 1);
	if (fread(b, 1, n, f) != (size_t)n) exit(2);
	fclose(f); *len = n; return b;
}

static void dump(const char *path, const uint8_t *b, size_t len) {
	FILE *f = fopen(path, "wb");
	if (!f || fwrite(b, 1, len, f) != len) { fprintf(stderr, "cannot write %s\n", path); exit(2); }
	fclose(f);
}

int main(int argc, char **argv) {
	OQS_SIG *s = OQS_SIG_new(ALG);
	if (!s) { fprintf(stderr, ALG " unavailable\n"); return 2; }
	if (argc == 4 && !strcmp(argv[1], "keygen")) {
		uint8_t *pk = malloc(s->length_public_key), *sk = malloc(s->length_secret_key);
		if (OQS_SIG_keypair(s, pk, sk) != OQS_SUCCESS) return 2;
		dump(argv[2], pk, s->length_public_key); dump(argv[3], sk, s->length_secret_key);
		return 0;
	}
	if (argc == 5 && !strcmp(argv[1], "sign")) {
		size_t ml, kl, sl; uint8_t *m = slurp(argv[2], &ml), *sk = slurp(argv[3], &kl), *sig = malloc(s->length_signature);
		if (kl != s->length_secret_key || OQS_SIG_sign(s, sig, &sl, m, ml, sk) != OQS_SUCCESS) return 2;
		dump(argv[4], sig, sl);
		return 0;
	}
	if (argc == 5 && !strcmp(argv[1], "verify")) {
		size_t ml, kl, sl; uint8_t *m = slurp(argv[2], &ml), *pk = slurp(argv[3], &kl), *sig = slurp(argv[4], &sl);
		if (kl != s->length_public_key) return 1;
		return OQS_SIG_verify(s, m, ml, sig, sl, pk) == OQS_SUCCESS ? 0 : 1;
	}
	fprintf(stderr, "usage: keygen PK SK | sign MSG SK SIG | verify MSG PK SIG\n");
	return 2;
}
