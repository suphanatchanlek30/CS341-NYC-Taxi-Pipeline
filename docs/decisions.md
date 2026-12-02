# Key design decisions

## D1. Quarantine instead of delete
- **Decision:** rows failing a record rule (null time, dropoff<pickup, pickup outside the batch month) go to `data/quarantine/` with a `reject_reason`; nothing is dropped silently.
- **Why:** failed data must stay traceable (Module 05). Counts reconcile: `raw = trusted + quarantined` is checked by `verify` for all 24 batches (493 rows total in H1 2024, all Yellow/Green).
- **Trade-off:** extra storage; rejected rows are not in any analysis until someone reviews them.

## D2. Success marker written last + atomic writes = safe reruns
- **Decision:** each batch writes to `*.tmp` then renames, and `_SUCCESS.json` is written only after `verify` passes. `check_batch` skips batches with a marker; `--force` reprocesses explicitly.
- **Why:** a crash after transform leaves data but no marker, so the next run recomputes that batch from scratch (replace, not append) — no duplicates (tested in `test_partial_failure_...`). Re-running a finished batch changes nothing (24/24 SKIPPED, 149,655,303 rows before and after).
- **Trade-off:** the marker proves the batch finished and verified, not that the rules are the right rules; changing rules needs `--force`.

## D3. DuckDB reading Parquet directly instead of Pandas
- **Decision:** all heavy steps are SQL over Parquet in DuckDB.
- **Why:** H1 2024 has ~150M rows (FHVHV alone ~121M); loading that into a DataFrame is the memory problem seen in Mission B. DuckDB reads only needed columns and streams the rest. A whole 24-batch run takes about 1.5 minutes on a laptop.
- **Trade-off:** still single-machine; SQL-in-strings is harder to unit test than functions.

## D4. Keep raw immutable; separate raw → trusted → curated
- **Decision:** `data/raw` is never modified (sha256 in `evidence/manifest.json`); trusted holds the common schema; curated holds enriched analysis-ready data.
- **Why:** when a rule changes we can rebuild from raw (Module 03: raw = preserve source).

## D5. Metric = valid trip records; all four types compared
- **Decision:** "most used" = number of valid trips, because it is the only measure that exists for all four types (FHV has no passenger/distance/fare; FHVHV has no passenger count). Yellow+Green is reported separately.
- **Why/limit:** the answer depends on whether FHV/FHVHV count as "taxi": FHVHV wins (80.8%) with all four; Yellow wins (98.4% of the two) if only street-hail taxis count.
