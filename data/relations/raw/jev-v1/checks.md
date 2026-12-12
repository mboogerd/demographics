# Consistency checks

- Targets answered: 197/197; filled cells: 38612
- Reciprocity: corr(M, M^T) = 0.902 over 19306 pairs (expect high but below 1; relations are mostly but not fully mutual)

## Largest asymmetries (worth eyeballing)

| A | B | A→B | B→A |
|---|---|---|---|
| PRK | KOR | 0.06 | 0.30 |
| KHM | TWN | 0.17 | 0.41 |
| BGD | ISR | 0.21 | 0.45 |
| CAF | FRA | 0.45 | 0.67 |
| AFG | IND | 0.36 | 0.58 |
| ISR | LBY | 0.33 | 0.11 |
| PAK | TWN | 0.26 | 0.47 |
| ISR | MLI | 0.46 | 0.25 |
| AFG | ISR | 0.15 | 0.36 |
| ISR | ZWE | 0.46 | 0.26 |
| ISR | ZAF | 0.40 | 0.20 |
| COM | ISR | 0.18 | 0.38 |
| MAR | ESP | 0.42 | 0.62 |
| SLB | TWN | 0.20 | 0.40 |
| ISR | NIC | 0.33 | 0.13 |

- Internal consistency: corr(r, mean(f, d)) = 0.983; 0 cells where r differs from mean(f, d) by more than 0.2
- Score spread on r: mean 0.53, std 0.07, share within 0.45-0.55: 71%

## Sanity pairs

| rater→target | r | expected | ok |
|---|---|---|---|
| CAN→USA | 0.93 | 0.6-1.0 | yes |
| USA→GBR | 0.95 | 0.7-1.0 | yes |
| DEU→FRA | 0.91 | 0.7-1.0 | yes |
| NZL→AUS | 0.92 | 0.7-1.0 | yes |
| RUS→BLR | 0.94 | 0.6-1.0 | yes |
| PRK→CHN | 0.81 | 0.55-1.0 | yes |
| IRN→ISR | 0.01 | 0.0-0.2 | yes |
| ISR→IRN | 0.02 | 0.0-0.2 | yes |
| PRK→KOR | 0.06 | 0.0-0.25 | yes |
| IND→PAK | 0.17 | 0.0-0.3 | yes |
| PAK→IND | 0.08 | 0.0-0.3 | yes |
| UKR→RUS | 0.02 | 0.0-0.15 | yes |
| ARM→AZE | 0.17 | 0.0-0.3 | yes |
| USA→PRK | 0.12 | 0.0-0.25 | yes |
| CHN→TWN | 0.18 | 0.0-0.35 | yes |

## Test-retest against comparison run

- corr = 1.000 over 980 cells; mean abs diff 0.002; 95th pct 0.007
