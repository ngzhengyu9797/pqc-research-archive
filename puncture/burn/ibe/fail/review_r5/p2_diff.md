| Item | Text | Rerun of repository script | Reviewer's code | Text stronger than computed? |
|---|---|---|---|---|
| 4b(e) A one slot forward | -51.308 | -51.30800 | -51.30800 | no |
| 4b(e) A one slot E-1/C-1 | -51.207 | -51.20799 | -51.20799 | no |
| 4b(e) A four slots | -195.59 | -195.59439 | -195.59439 | no |
| 4b(e) A two slots | -100.75 | -100.75510 | - | no |
| 4b(e) A three slots | -148.83 | -148.83263 | - | no |
| 4b(e) A lambda=1/22000 forward | -51.3 | -51.30005 | - | no |
| 4b(e) A lambda=1/22000 transfer | -51.2 | -51.20005 | - | no |
| 4b(e) A exact V forward | -51.35 | -51.34950 | -51.34957 | yes, by 0.00050 |
| 4b(e) A exact V transfer | -51.249 | -51.24941 | - | no |
| 4b(e) B one slot forward | -27.577 | -27.57753 | -27.57753 | no |
| 4b(e) B one slot E-1/C-1 | -27.523 | -27.52377 | -27.52377 | no |
| 4b(e) B four slots | -108.4 | -108.40299 | -108.40299 | no |
| 4b(e) B heuristic | -56.9 | -56.92402 | -56.96091 | no |
| 4b(e) C one slot forward | -39.669 | -39.66927 | -39.66927 | no |
| 4b(e) C one slot E-1/C-1 | -39.591 | -39.59194 | -39.59194 | no |
| 4b(e) C four slots | -145.91 | -145.91731 | -145.91731 | no |
| 4b(e) C heuristic | -51.4 | -51.47269 | -51.55727 | no |
| 4c(c) A Chernoff | -51.208 | -51.20799 | -51.20799 | yes, by 0.00001 |
| 4c(c) A Gaussian tail | -55.573 | -55.57307 | -55.57303 | no |
| 4c(c) B Chernoff | -27.524 | -27.52377 | -27.52377 | yes, by 0.00023 |
| 4c(c) B Gaussian tail | -31.608 | -31.60827 | -31.60793 | no |
| 4c(c) ternary low Chernoff | -42.873 | -42.87333 | -42.87333 | no |
| 4c(c) ternary low Gaussian tail | -47.181 | -47.18139 | -47.18093 | no |
| 4c(c) var1 du22 nearest Chernoff | -25.756 | -25.75642 | -25.75642 | no |
| 4c(c) var1 du22 nearest Gaussian tail | -29.767 | -29.76664 | -29.76796 | yes, by 0.00036 |
| 4c(c) var1 du22 low Chernoff | -35.957 | -35.95743 | -35.95743 | no |
| 4c(c) var1 du22 low Gaussian tail | -40.122 | -40.12214 | -40.12155 | no |
| 4c(c) C Chernoff | -39.592 | -39.59194 | -39.59194 | yes, by 0.00006 |
| 4c(c) C Gaussian tail | -43.62 | -43.62018 | -43.62018 | no |
| 4c(c) C low Chernoff | -25.306 | -25.30599 | -25.30599 | yes, by 0.00001 |
| 4c(c) C low Gaussian tail | -29.189 | -29.18883 | -29.18883 | yes, by 0.00017 |
| 4c(d) var1 dv3 Chernoff | -35.41 | -35.40988 | -35.40988 | yes, by 0.00012 |
| 4c(d) var1 dv3 Gaussian tail | -39.576 | -39.57617 | -39.57621 | no |
| 4c(d) ternary dv3 low Chernoff | -29.213 | -29.21310 | -29.21310 | no |
| 4c(d) ternary dv3 low Gaussian tail | -33.314 | -33.31446 | -33.31420 | no |
| 4c(d) ternary dv3 nearest Chernoff | -17.868 | -17.86762 | -17.86762 | yes, by 0.00038 |
| 4c(d) ternary dv3 nearest Gaussian tail | -21.74 | -21.74012 | -21.73981 | no |
| 4c(d) var1 du22 dv3 low Chernoff | -24.135 | -24.13531 | -24.13531 | no |
| 4c(d) var1 du22 dv3 low Gaussian tail | -28.099 | -28.09899 | -28.09832 | yes, by 0.00001 |
| 4c(d) var1 dv3 four slots Gaussian | -152.92 | -152.91536 | -152.91900 | yes, by 0.00464 |
| 4c(d) ternary dv3 low four slots Gaussian | -130.11 | -130.11248 | -130.11310 | no |
| 4c(d) ternary dv3 nearest four slots Gaussian | -85.98 | -85.97552 | -85.97520 | yes, by 0.00448 |
| 4c(d) var1 du22 dv3 low four slots Gaussian | -109.1 | -109.09941 | -109.10099 | yes, by 0.00059 |

Gain of the Gaussian tail over Chernoff (bits, one slot, after transfer):
A 4.365, B 4.084, B-low 4.308, D-nearest 4.010, D 4.165, E 4.166, F 4.101, F-nearest 3.872, G 3.964, C 4.028, C-low 3.883

| Row | Part 1 (reviewer, frozen) forward p1 Chernoff / sharp | repository forward p1 Chernoff / Gaussian | Part 1 real p1 / p4 (sharp) | repository-formula real p1 / p4 (Gaussian tail, reviewer's code) |
|---|---|---|---|---|
| A | -51.35 / -55.87 | -51.31 / -55.68 | -55.77 / -213.59 | -55.57 / -212.88 |
| B | -27.59 / -31.77 | -27.58 / -31.67 | -31.71 / -125.08 | -31.61 / -124.68 |
| B-low | -42.98 / -47.41 | -42.96 / -47.27 | -47.32 / -183.69 | -47.18 / -183.18 |
| D-nearest | -25.82 / -29.97 | -25.81 / -29.82 | -29.91 / -117.63 | -29.77 / -117.07 |
| D | -35.14 / -39.45 | -36.03 / -40.20 | -39.38 / -153.07 | -40.12 / -154.65 |
| E | -35.51 / -39.82 | -35.48 / -39.65 | -39.75 / -153.56 | -39.58 / -152.92 |
| F | -29.29 / -33.50 | -29.27 / -33.38 | -33.44 / -130.59 | -33.31 / -130.11 |
| C | -37.97 / -42.36 | -39.67 / -43.71 | -42.28 / -158.64 | -43.62 / -161.79 |
