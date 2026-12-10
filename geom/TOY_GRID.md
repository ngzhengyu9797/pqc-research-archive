# Toy experiment: 17 x 17 grid, 2 bits, noise -1/0/+1 on each coordinate (not a security parameter)

Cost model: decoder = arithmetic circuit over F_17 on the received (x, y); output bits are the field elements 0/1.
Counted: multiplications between two input-dependent values. Free: additions, multiplication by public constants.
Reproduce: `python3 verify.py` (needs one_axis5.pkl from `python3 one_axis5.py`); output in verify.out.

## Design 1: independent (one bit per axis) - 6 multiplications, optimal for this layout in this model
Points (4,4) (4,12) (12,4) (12,12) for 00 01 10 11. Per axis (same for y):
    u = x*x;  v = u*(u + 11x);  w = x*(15v + 3u + x + 7);  bit = w + 15   (mod 17)
Lower bound (proof, by exhaustive linear solve in uni.py): for every placement of two disjoint triples on one axis,
no polynomial of degree <= 4 is 0 on one triple and 1 on the other; degree 5 always works. t multiplications give
degree <= 2^t, so each axis needs 3. Verified 36/36.

## Design 2: joint (four points chosen together, shared intermediates) - 5 multiplications
Points (1,0) (4,0) (7,0) (10,0) for 00 01 10 11; the decoder ignores y.
    a = x*x;  b = a*a;  c = b*b
    m4 = (x + a + 10b + 8c) * (10x + 6a + 7b + c)
    m5 = (a + 12b + 14c + 10 m4) * (2x + 12b + c)
    bit1 = 16x + 14a + 7 m4 + 5 m5
    bit2 = 8x + 14a + 12b + 10 m4 + 14 m5      (mod 17)
Verified 36/36. Saving: 1 multiplication of 6.

## What is proved and what is only searched
- CONDITIONAL on my circuit-normal-form argument (exhaustive within that form, one_axis.py + one_axis2.py): with all four points on one axis, 4 multiplications are
  impossible (no 3-multiplication function is constant on each cluster without being constant), so 5 is optimal
  for one-axis layouts.
- The enumeration is exhaustive (quartic2d.py, 1,508,598 polynomials up to scaling); the 4-multiplication lower bound drawn from it is CONDITIONAL on my elimination/normal-form argument: no polynomial of total degree <= 4 in
  (x, y) is constant on two 3x3 boxes with different values. Hence any layout needs >= 3 multiplications for one
  bit and >= 4 for two bits (eliminating the last product between the two bits leaves such a function).
- NOT SEARCHED EXHAUSTIVELY: layouts where the bits depend on both coordinates, at 4 or 5 multiplications. A
  parameter count suggests they are over-constrained (36 constrained points against few circuit parameters), but
  that is a heuristic, not a proof. So 4 is neither found nor excluded.

## Why this is not yet a geometry result
- The saving comes from packing: design 2 puts four levels on one coordinate and uses all the room (clusters
  touch; 12 of 17 values are used). Design 1's points are 8 apart and could tolerate +-3 with a larger decoder.
  At equal noise tolerance per unit of modulus this is ordinary multi-level signalling, with its known cost.
- Design 2 does not use the second dimension at all, so it shows nothing about two-dimensional geometry.
- The model is field arithmetic at a toy prime. Real masked decoders use conversions or table lookups. In a lookup
  model: design 1 needs two protected 17-entry lookups, design 2 one protected 17-entry lookup with a 2-bit
  output, a general 2-D design one 289-entry lookup. Not costed further.
- Circuit normal forms assumed in the exhaustive parts: products are taken modulo the span of earlier values and
  constants (my derivation of the normal form; not independently checked).

## Closing record (Ng/Astra review; explicit decoders independently re-checked by Astra, 36/36 each)
| Decoder as written | Secret multiplications | Sequential multiplication depth | Minimum spacing between centres on the used axes |
|---|---:|---:|---:|
| Independent | 6 | 3 | 8 |
| Packed | 5 | 5 | 3 |
(Depth and spacing re-checked against the equations above: u, v, w is a chain of 3 and the two axes run in
parallel; a, b, c, m4, m5 is a chain of 5.)
- Five is a VERIFIED UPPER BOUND. One-axis optimality (5) and the lower bound of 4 for arbitrary layouts are
  conditional on the circuit-normal-form argument, which only I have checked. A four-multiplication two-coordinate
  decoder remains possible on the evidence available; that search was not run.
- The packed design wins on multiplication count; the independent design has the shorter dependency chain and more
  room between code points. Both meet the specified +-1 requirement.
- Reason to stop for the KEM goal: in Sable (Scabbard Table 6, order 3) removing decoding entirely saves 280k
  cycles against the 2,132k needed to reach the order-2 budget. Settling the toy optimum would not close that gap.
- Reopen the geometry question when there is a concrete KEM in which protected decoding is a large enough share of
  the cost that improving it could change the masking order the receiver can afford.
ARCHIVED. No KEM built.
