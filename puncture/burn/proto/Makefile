# Same compiler flags as the upstream pq-crystals/kyber avx2 Makefile.
# fourslot.c / fourslot.h are ../../proto copies with the burn_* functions appended.
KYBER ?= ../../../ext/kyber/avx2
CC ?= cc
CFLAGS = -Wall -Wextra -mavx2 -mbmi2 -mpopcnt -march=native -mtune=native -O3 -fomit-frame-pointer -DKYBER_K=3 -I$(KYBER)
KSRC = kem.c indcpa.c polyvec.c poly.c fq.S shuffle.S ntt.S invntt.S basemul.S consts.c rejsample.c cbd.c verify.c \
  fips202.c fips202x4.c symmetric-shake.c randombytes.c keccak4x/KeccakP-1600-times4-SIMD256.c
SRC = fourslot.c $(addprefix $(KYBER)/,$(KSRC))
all: bench_burn
bench_burn: bench_burn.c fourslot.c fourslot.h
	$(CC) $(CFLAGS) -o $@ bench_burn.c $(SRC)
clean:
	rm -f bench_burn
