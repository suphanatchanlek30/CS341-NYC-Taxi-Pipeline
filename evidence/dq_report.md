# Data quality report
batches verified: 24/24

| type | month | raw | trusted | quarantined | reasons | neg dist | zero dist | neg fare | null pax | verify |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|
| fhv | 2024-01 | 1,290,116 | 1,290,116 | 0 | - | 0 | 0 | 0 | 1,290,116 | PASS |
| fhv | 2024-02 | 1,176,093 | 1,176,093 | 0 | - | 0 | 0 | 0 | 1,176,093 | PASS |
| fhv | 2024-03 | 1,469,352 | 1,469,352 | 0 | - | 0 | 0 | 0 | 1,469,352 | PASS |
| fhv | 2024-04 | 1,444,626 | 1,444,626 | 0 | - | 0 | 0 | 0 | 1,444,626 | PASS |
| fhv | 2024-05 | 1,352,502 | 1,352,502 | 0 | - | 0 | 0 | 0 | 1,352,502 | PASS |
| fhv | 2024-06 | 1,386,539 | 1,386,539 | 0 | - | 0 | 0 | 0 | 1,386,539 | PASS |
| fhvhv | 2024-01 | 19,663,930 | 19,663,930 | 0 | - | 0 | 3,286 | 191 | 19,663,930 | PASS |
| fhvhv | 2024-02 | 19,359,148 | 19,359,148 | 0 | - | 0 | 3,082 | 8,512 | 19,359,148 | PASS |
| fhvhv | 2024-03 | 21,280,788 | 21,280,788 | 0 | - | 0 | 2,954 | 1,080 | 21,280,788 | PASS |
| fhvhv | 2024-04 | 19,733,038 | 19,733,038 | 0 | - | 0 | 2,508 | 673 | 19,733,038 | PASS |
| fhvhv | 2024-05 | 20,704,538 | 20,704,538 | 0 | - | 0 | 2,510 | 266 | 20,704,538 | PASS |
| fhvhv | 2024-06 | 20,123,226 | 20,123,226 | 0 | - | 0 | 2,655 | 199 | 20,123,226 | PASS |
| green | 2024-01 | 56,551 | 56,549 | 2 | {'pickup_outside_batch_month': 2} | 0 | 2,870 | 182 | 3,415 | PASS |
| green | 2024-02 | 53,577 | 53,571 | 6 | {'pickup_outside_batch_month': 6} | 0 | 2,845 | 172 | 2,928 | PASS |
| green | 2024-03 | 57,457 | 57,447 | 10 | {'pickup_outside_batch_month': 10} | 0 | 3,017 | 195 | 2,097 | PASS |
| green | 2024-04 | 56,471 | 56,467 | 4 | {'pickup_outside_batch_month': 4} | 0 | 3,196 | 213 | 1,988 | PASS |
| green | 2024-05 | 61,003 | 60,994 | 9 | {'pickup_outside_batch_month': 9} | 0 | 3,105 | 222 | 1,892 | PASS |
| green | 2024-06 | 54,748 | 54,735 | 13 | {'pickup_outside_batch_month': 13} | 0 | 2,728 | 184 | 1,899 | PASS |
| yellow | 2024-01 | 2,964,624 | 2,964,550 | 74 | {'pickup_outside_batch_month': 18, 'dropoff_before_pickup': 56} | 0 | 60,371 | 37,447 | 140,114 | PASS |
| yellow | 2024-02 | 3,007,526 | 3,007,504 | 22 | {'pickup_outside_batch_month': 15, 'dropoff_before_pickup': 7} | 0 | 68,224 | 40,654 | 185,610 | PASS |
| yellow | 2024-03 | 3,582,628 | 3,582,488 | 140 | {'pickup_outside_batch_month': 23, 'dropoff_before_pickup': 117} | 0 | 87,168 | 58,464 | 426,093 | PASS |
| yellow | 2024-04 | 3,514,289 | 3,514,210 | 79 | {'pickup_outside_batch_month': 9, 'dropoff_before_pickup': 70} | 0 | 45,813 | 57,568 | 408,516 | PASS |
| yellow | 2024-05 | 3,723,833 | 3,723,758 | 75 | {'dropoff_before_pickup': 42, 'pickup_outside_batch_month': 33} | 0 | 49,790 | 59,947 | 404,629 | PASS |
| yellow | 2024-06 | 3,539,193 | 3,539,134 | 59 | {'pickup_outside_batch_month': 51, 'dropoff_before_pickup': 8} | 0 | 52,952 | 61,664 | 410,780 | PASS |
