# Answer: most used taxi type, first half of 2024

Status: **COMPLETE (24/24 batches verified)**

**Metric:** number of valid trip records (rows that pass the data-quality rules; see evidence/dq_report.md).

| rank | taxi type | valid trips | share |
|---:|---|---:|---:|
| 1 | fhvhv | 120,864,668 | 80.76% |
| 2 | yellow | 20,331,644 | 13.59% |
| 3 | fhv | 8,119,228 | 5.43% |
| 4 | green | 339,763 | 0.23% |

**Result:** `fhvhv` is the most used type (120,864,668 trips, 80.76%).

Restricted to TLC street-hail taxis (yellow + green): `yellow` (20,331,644 trips).

## Robustness
- Raw ranking: ['fhvhv', 'yellow', 'fhv', 'green']  |  cleaned ranking: ['fhvhv', 'yellow', 'fhv', 'green']  -> winner changed by cleaning: **False** (493 rows quarantined).
- Alternative definitions are in outputs/alt_metrics_by_type.csv. passenger_count exists only for yellow/green, distance for yellow/green/fhvhv, and fhv has neither, so only the trip-count metric compares all four types.
