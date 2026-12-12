# Consistency checks

- Targets answered: 5/197; filled cells: 980
- Reciprocity: corr(M, M^T) = 0.985 over 10 pairs (expect high but below 1; relations are mostly but not fully mutual)

## Largest asymmetries (worth eyeballing)

| A | B | A→B | B→A |
|---|---|---|---|
| IRN | NLD | 0.37 | 0.31 |
| IRN | KEN | 0.52 | 0.48 |
| KEN | NLD | 0.58 | 0.61 |
| IRN | USA | 0.24 | 0.27 |
| BRA | USA | 0.58 | 0.60 |
| NLD | USA | 0.87 | 0.89 |
| BRA | IRN | 0.52 | 0.53 |
| BRA | NLD | 0.59 | 0.60 |
| KEN | USA | 0.69 | 0.69 |
| BRA | KEN | 0.55 | 0.56 |

- Internal consistency: corr(r, mean(f, d)) = 0.980; 3 cells where r differs from mean(f, d) by more than 0.2
- Score spread on r: mean 0.55, std 0.11, share within 0.45-0.55: 1%

## Sanity pairs

| rater→target | r | expected | ok |
|---|---|---|---|
| CAN→USA | 0.93 | 0.6-1.0 | yes |
| ISR→IRN | 0.25 | 0.0-0.2 | **NO** |
