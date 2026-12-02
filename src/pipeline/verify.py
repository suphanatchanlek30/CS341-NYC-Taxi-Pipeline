"""Task 6 - verify: 'execution success != data correctness'. Re-check the outputs; only then write _SUCCESS.json."""
import json, os, datetime as dt
import duckdb
from .common import batch_dir, raw_file, load_config, month_bounds
from .check import marker_path

CENTRAL = None


def verify_batch(cfg, taxi_type, batch_id):
    tdir = batch_dir(cfg, "trusted", taxi_type, batch_id)
    stats = json.loads((tdir / "_stats.json").read_text())
    con = duckdb.connect()
    one = lambda q: con.execute(q).fetchone()[0]
    t = f"read_parquet('{tdir}/part-0.parquet')"
    q = f"read_parquet('{batch_dir(cfg, 'quarantine', taxi_type, batch_id)}/rejected.parquet')"
    c = f"read_parquet('{batch_dir(cfg, 'curated', taxi_type, batch_id)}/part-0.parquet')"
    start, end = month_bounds(batch_id)
    central = load_config("schema_mapping.yml")["central_schema"]
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {t}").fetchall()]
    raw_n = one(f"SELECT count(*) FROM read_parquet('{raw_file(cfg, taxi_type, batch_id)}')")  # independent re-read
    trusted_n, quar_n, cur_n = one(f"SELECT count(*) FROM {t}"), one(f"SELECT count(*) FROM {q}"), one(f"SELECT count(*) FROM {c}")
    checks = {
        "raw_equals_trusted_plus_quarantine": raw_n == trusted_n + quar_n,
        "stats_match_files": stats["trusted_rows"] == trusted_n and stats["quarantined_rows"] == quar_n,
        "curated_equals_trusted": cur_n == trusted_n,
        "schema_matches_contract": cols == central,
        "required_fields_no_nulls": one(f"""SELECT count(*) FROM {t} WHERE pickup_ts IS NULL OR dropoff_ts IS NULL
            OR taxi_type IS NULL OR batch_id IS NULL OR source_file IS NULL""") == 0,
        "all_pickups_in_batch_month": one(f"""SELECT count(*) FROM {t} WHERE pickup_ts < TIMESTAMP '{start}'
            OR pickup_ts >= TIMESTAMP '{end}'""") == 0,
        "no_dropoff_before_pickup": one(f"SELECT count(*) FROM {t} WHERE dropoff_ts < pickup_ts") == 0,
        "single_batch_id": one(f"SELECT count(DISTINCT batch_id) FROM {t}") == 1,
    }
    ok = all(checks.values())
    details = {"checks": checks, "raw_rows": raw_n, "trusted_rows": trusted_n,
               "quarantined_rows": quar_n, "curated_rows": cur_n}
    if ok:  # marker is the LAST thing written -> its existence proves the whole batch finished and verified
        m = marker_path(cfg, taxi_type, batch_id)
        body = {"taxi_type": taxi_type, "batch_id": batch_id, **{k: details[k] for k in
                ("raw_rows", "trusted_rows", "quarantined_rows", "curated_rows")},
                "checks": checks, "finished_at": dt.datetime.now().isoformat(timespec="seconds")}
        tmp = m.with_name(m.name + ".tmp")
        tmp.write_text(json.dumps(body, indent=2)); os.replace(tmp, m)
    return ok, details
