"""verify / curate / end-to-end idempotency tests (synthetic data, no network)."""
import datetime as dt
import duckdb
from pipeline.common import raw_file, batch_dir, path
from pipeline.check import marker_path
from pipeline.cli import run_batch
from pipeline.verify import verify_batch
from pipeline.curate import curate_batch
from pipeline.transform import transform_batch
from test_phase2 import cfg, make_yellow, ROWS, GOOD  # reuse fixtures/helpers  # noqa: F401


def zones(cfg):
    p = path(cfg, "raw"); p.mkdir(parents=True, exist_ok=True)
    (p / "taxi_zone_lookup.csv").write_text('LocationID,Borough,Zone,service_zone\n1,EWR,Newark,EWR\n2,Queens,Jamaica,Boro Zone\n')


def build(cfg, rows=ROWS):
    make_yellow(cfg, rows); zones(cfg)
    transform_batch(cfg, "yellow", "2024-01"); curate_batch(cfg, "yellow", "2024-01")


def test_curate_joins_zone_and_derives_columns(cfg):
    build(cfg)
    f = batch_dir(cfg, "curated", "yellow", "2024-01") / "part-0.parquet"
    r = duckdb.connect().execute(f"SELECT pu_borough, do_borough, pickup_hour, trip_duration_min FROM '{f}'").fetchall()
    assert r == [("EWR", "Queens", 10, 20.0)]


def test_verify_passes_and_writes_marker_last(cfg):
    build(cfg)
    assert not marker_path(cfg, "yellow", "2024-01").exists()
    ok, d = verify_batch(cfg, "yellow", "2024-01")
    assert ok and marker_path(cfg, "yellow", "2024-01").exists() and d["raw_rows"] == 5


def test_verify_detects_tampered_output_and_writes_no_marker(cfg):
    build(cfg)
    t = batch_dir(cfg, "trusted", "yellow", "2024-01") / "part-0.parquet"
    duckdb.connect().execute(f"COPY (SELECT * FROM '{t}' WHERE false) TO '{t}.new' (FORMAT parquet)")
    import os; os.replace(f"{t}.new", t)   # simulate lost rows
    ok, d = verify_batch(cfg, "yellow", "2024-01")
    assert not ok and not d["checks"]["stats_match_files"]
    assert not marker_path(cfg, "yellow", "2024-01").exists()


def test_end_to_end_rerun_skips_and_force_does_not_duplicate(cfg):
    make_yellow(cfg, ROWS); zones(cfg)
    assert run_batch(cfg, "t1", "yellow", "2024-01") == "SUCCESS"
    assert run_batch(cfg, "t2", "yellow", "2024-01") == "SKIPPED"          # idempotent
    assert run_batch(cfg, "t3", "yellow", "2024-01", force=True) == "SUCCESS"
    f = batch_dir(cfg, "curated", "yellow", "2024-01") / "part-0.parquet"
    assert duckdb.connect().execute(f"SELECT count(*) FROM '{f}'").fetchone()[0] == 1


def test_end_to_end_bad_file_fails_validation_without_marker(cfg):
    f = raw_file(cfg, "yellow", "2024-01"); f.parent.mkdir(parents=True); f.write_bytes(b"garbage")
    zones(cfg)
    assert run_batch(cfg, "t1", "yellow", "2024-01") == "FAILED_VALIDATION"
    assert not marker_path(cfg, "yellow", "2024-01").exists()


def test_partial_failure_leaves_no_marker_and_rerun_recovers(cfg):
    make_yellow(cfg, ROWS); zones(cfg)
    transform_batch(cfg, "yellow", "2024-01")        # crashed after transform: data written, no marker
    assert check_state(cfg) == "NEW"
    assert run_batch(cfg, "t1", "yellow", "2024-01") == "SUCCESS"
    f = batch_dir(cfg, "trusted", "yellow", "2024-01") / "part-0.parquet"
    assert duckdb.connect().execute(f"SELECT count(*) FROM '{f}'").fetchone()[0] == 1   # not duplicated


def check_state(cfg):
    from pipeline.check import check_batch
    return check_batch(cfg, "yellow", "2024-01")[0]
