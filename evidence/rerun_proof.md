# Evidence: rerun, new data, bad data (actual runs, 2026-12-02)

| scenario | command | result | raw output |
|---|---|---|---|
| First full run | `python -m pipeline.cli run` | 24/24 batches SUCCESS | run_log_20261202T202821-*.jsonl |
| Rerun, same input | `python -m pipeline.cli run` | 24/24 SKIPPED (`ALREADY_PROCESSED`); curated rows 149,655,303 before and after; answer.md identical | demo_rerun_output.txt |
| New month arrives | `run --type green --month 2024-07` | ingest -> validate PASS -> transform -> curate -> verify PASS -> SUCCESS; other batches untouched | demo_new_month_output.txt |
| Corrupt file arrives | (garbage bytes as yellow 2024-08) `run --type yellow --month 2024-08` | validate FAIL (`readable_parquet: False`) -> FAILED_VALIDATION; no trusted output, no `_SUCCESS` marker | demo_bad_file_output.txt |
| Partial failure | tests/test_phase3.py::test_partial_failure_leaves_no_marker_and_rerun_recovers | rerun after crash recovers without duplicate rows | pytest |
