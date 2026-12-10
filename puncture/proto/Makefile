# Same compiler flags as the upstream pq-crystals/kyber avx2 Makefile.
KYBER ?= ../../ext/kyber/avx2
CC ?= cc
CFLAGS = -Wall -Wextra -mavx2 -mbmi2 -mpopcnt -march=native -mtune=native -O3 -fomit-frame-pointer -DKYBER_K=3 -I$(KYBER)
KSRC = kem.c indcpa.c polyvec.c poly.c fq.S shuffle.S ntt.S invntt.S basemul.S consts.c rejsample.c cbd.c verify.c \
  fips202.c fips202x4.c symmetric-shake.c randombytes.c keccak4x/KeccakP-1600-times4-SIMD256.c
SRC = fourslot.c $(addprefix $(KYBER)/,$(KSRC))
all: test_fourslot bench_fourslot test_witness
test_fourslot: test_fourslot.c fourslot.c fourslot.h
	$(CC) $(CFLAGS) -o $@ test_fourslot.c $(SRC)
bench_fourslot: bench_fourslot.c fourslot.c fourslot.h
	$(CC) $(CFLAGS) -o $@ bench_fourslot.c $(SRC)
test_witness: test_witness.c fourslot.c fourslot.h
	$(CC) $(CFLAGS) -o $@ test_witness.c $(addprefix $(KYBER)/,$(KSRC))
clean:
	rm -f test_fourslot bench_fourslot test_witness
