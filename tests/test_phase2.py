"""Tests on tiny synthetic data (no network). Run: .venv/bin/pytest"""
import datetime as dt
import duckdb, pytest
from pipeline.common import load_config, raw_file, batch_dir
from pipeline.validate import validate_file
from pipeline.transform import transform_batch
from pipeline.check import check_batch, marker_path
from pipeline.ingest import ingest_file


@pytest.fixture
def cfg(tmp_path):
    c = load_config()
    c["paths"] = {k: str(tmp_path / k) for k in c["paths"]}  # absolute -> isolated
    return c


def make_yellow(cfg, rows, batch="2024-01"):
    f = raw_file(cfg, "yellow", batch)
    f.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("""CREATE TABLE t(tpep_pickup_datetime TIMESTAMP, tpep_dropoff_datetime TIMESTAMP,
        PULocationID INTEGER, DOLocationID INTEGER, passenger_count BIGINT,
        trip_distance DOUBLE, fare_amount DOUBLE)""")
    for r in rows:
        con.execute("INSERT INTO t VALUES (?,?,1,2,1,1.0,5.0)", r)
    con.execute(f"COPY t TO '{f}' (FORMAT parquet)")


D = dt.datetime
GOOD = (D(2024, 1, 5, 10), D(2024, 1, 5, 10, 20))
ROWS = [GOOD,
        (D(2024, 1, 6, 10), D(2024, 1, 6, 9)),        # dropoff before pickup
        (D(2002, 12, 31, 22), D(2024, 1, 1, 1)),      # pickup outside month
        (None, D(2024, 1, 7, 1)),                     # null pickup
        (D(2024, 1, 8, 1), None)]                     # null dropoff


def test_transform_splits_and_conserves_rows(cfg):
    make_yellow(cfg, ROWS)
    s = transform_batch(cfg, "yellow", "2024-01")
    assert s["raw_rows"] == 5 and s["trusted_rows"] == 1
    assert s["trusted_rows"] + s["quarantined_rows"] == s["raw_rows"]   # nothing silently lost
    assert s["quarantine_reasons"] == {"dropoff_before_pickup": 1, "pickup_outside_batch_month": 1,
                                       "null_pickup": 1, "null_dropoff": 1}


def test_transform_central_schema_and_lineage(cfg):
    make_yellow(cfg, [GOOD])
    transform_batch(cfg, "yellow", "2024-01")
    f = batch_dir(cfg, "trusted", "yellow", "2024-01") / "part-0.parquet"
    cols = [r[0] for r in duckdb.connect().execute(f"DESCRIBE SELECT * FROM '{f}'").fetchall()]
    assert cols == ["taxi_type", "batch_id", "pickup_ts", "dropoff_ts", "pu_location_id", "do_location_id",
                    "passenger_count", "trip_distance", "fare_amount", "source_file", "ingested_at"]


def test_transform_rerun_does_not_duplicate(cfg):
    make_yellow(cfg, ROWS)
    transform_batch(cfg, "yellow", "2024-01")
    s = transform_batch(cfg, "yellow", "2024-01")
    f = batch_dir(cfg, "trusted", "yellow", "2024-01") / "part-0.parquet"
    assert duckdb.connect().execute(f"SELECT count(*) FROM '{f}'").fetchone()[0] == s["trusted_rows"] == 1


def test_validate_passes_good_file(cfg):
    make_yellow(cfg, ROWS)
    ok, d = validate_file(cfg, "yellow", "2024-01")
    assert ok and d["row_count"] == 5


def test_validate_fails_missing_file(cfg):
    ok, d = validate_file(cfg, "yellow", "2024-01")
    assert not ok and d["checks"]["file_exists"] is False


def test_validate_fails_corrupt_file(cfg):
    f = raw_file(cfg, "yellow", "2024-01"); f.parent.mkdir(parents=True)
    f.write_bytes(b"not a parquet file")
    ok, d = validate_file(cfg, "yellow", "2024-01")
    assert not ok and d["checks"]["readable_parquet"] is False


def test_validate_fails_missing_column(cfg):
    f = raw_file(cfg, "yellow", "2024-01"); f.parent.mkdir(parents=True)
    duckdb.connect().execute(f"COPY (SELECT 1 AS foo) TO '{f}' (FORMAT parquet)")
    ok, d = validate_file(cfg, "yellow", "2024-01")
    assert not ok and "tpep_pickup_datetime" in d["missing_columns"]


def test_validate_fails_empty_file(cfg):
    make_yellow(cfg, [])
    ok, d = validate_file(cfg, "yellow", "2024-01")
    assert not ok and d["checks"]["row_count_gt_0"] is False


def test_check_batch_reads_success_marker(cfg):
    assert check_batch(cfg, "yellow", "2024-01")[0] == "NEW"
    m = marker_path(cfg, "yellow", "2024-01"); m.parent.mkdir(parents=True)
    m.write_text('{"rows": 1}')
    assert check_batch(cfg, "yellow", "2024-01")[0] == "ALREADY_PROCESSED"


def test_ingest_skips_existing_and_records_checksum(cfg, tmp_path):
    dest = tmp_path / "raw" / "x.csv"; dest.parent.mkdir(parents=True)
    dest.write_text("a,b\n1,2\n")
    action, info = ingest_file(cfg, "http://invalid.example/x.csv", dest)  # must NOT hit network
    assert action == "skipped_exists" and len(info["sha256"]) == 64
