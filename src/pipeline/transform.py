"""Task 4 - transform: map to central schema, apply record-level rules, split trusted vs quarantine.

Record rules (first matching reason wins; nothing is silently dropped):
  null_pickup | null_dropoff | dropoff_before_pickup | pickup_outside_batch_month
Writes to a temp dir then renames, so a crash never leaves a half-written batch looking finished.
"""
import json, shutil, datetime as dt
import duckdb
from .common import load_config, raw_file, batch_dir, month_bounds

REASON_CASE = """CASE
  WHEN pickup_ts IS NULL THEN 'null_pickup'
  WHEN dropoff_ts IS NULL THEN 'null_dropoff'
  WHEN dropoff_ts < pickup_ts THEN 'dropoff_before_pickup'
  WHEN pickup_ts < TIMESTAMP '{start}' OR pickup_ts >= TIMESTAMP '{end}' THEN 'pickup_outside_batch_month'
  ELSE NULL END"""


def _select_sql(taxi_type, batch_id, src, ingested_at):
    m = load_config("schema_mapping.yml")["types"][taxi_type]
    col = lambda k, cast: f'CAST("{m[k]}" AS {cast})' if m[k] else f"CAST(NULL AS {cast})"
    return f"""
      SELECT '{taxi_type}' AS taxi_type, '{batch_id}' AS batch_id,
             {col('pickup_ts','TIMESTAMP')} AS pickup_ts,
             {col('dropoff_ts','TIMESTAMP')} AS dropoff_ts,
             {col('pu_location_id','INTEGER')} AS pu_location_id,
             {col('do_location_id','INTEGER')} AS do_location_id,
             {col('passenger_count','INTEGER')} AS passenger_count,
             {col('trip_distance','DOUBLE')} AS trip_distance,
             {col('fare_amount','DOUBLE')} AS fare_amount,
             '{src.name}' AS source_file, TIMESTAMP '{ingested_at}' AS ingested_at
      FROM read_parquet('{src}')"""


def transform_batch(cfg, taxi_type, batch_id):
    src = raw_file(cfg, taxi_type, batch_id)
    start, end = month_bounds(batch_id)
    ingested_at = dt.datetime.now().isoformat(sep=" ", timespec="seconds")
    reason = REASON_CASE.format(start=start, end=end)
    trusted = batch_dir(cfg, "trusted", taxi_type, batch_id)
    quar = batch_dir(cfg, "quarantine", taxi_type, batch_id)
    tmp_t, tmp_q = trusted.with_name(trusted.name + ".tmp"), quar.with_name(quar.name + ".tmp")
    for p in (tmp_t, tmp_q):
        shutil.rmtree(p, ignore_errors=True)
        p.mkdir(parents=True)

    con = duckdb.connect()
    con.execute(f"CREATE VIEW mapped AS {_select_sql(taxi_type, batch_id, src, ingested_at)}")
    con.execute(f"CREATE VIEW tagged AS SELECT *, {reason} AS reject_reason FROM mapped")
    con.execute(f"COPY (SELECT * EXCLUDE (reject_reason) FROM tagged WHERE reject_reason IS NULL) "
                f"TO '{tmp_t}/part-0.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"COPY (SELECT * FROM tagged WHERE reject_reason IS NOT NULL) "
                f"TO '{tmp_q}/rejected.parquet' (FORMAT parquet, COMPRESSION zstd)")
    raw_n = con.execute("SELECT count(*) FROM mapped").fetchone()[0]
    trusted_n = con.execute(f"SELECT count(*) FROM read_parquet('{tmp_t}/part-0.parquet')").fetchone()[0]
    reasons = dict(con.execute(
        f"SELECT reject_reason, count(*) FROM read_parquet('{tmp_q}/rejected.parquet') GROUP BY 1").fetchall())
    # soft flags: counted for DQ evidence but NOT rejected (they don't affect the trip-count metric)
    flags = con.execute(f"""SELECT count(*) FILTER (WHERE trip_distance < 0), count(*) FILTER (WHERE trip_distance = 0),
        count(*) FILTER (WHERE fare_amount < 0), count(*) FILTER (WHERE passenger_count IS NULL),
        count(*) FILTER (WHERE trip_distance IS NULL), count(*) FILTER (WHERE fare_amount IS NULL)
        FROM read_parquet('{tmp_t}/part-0.parquet')""").fetchone()
    soft = dict(zip(["negative_distance", "zero_distance", "negative_fare", "null_passenger_count",
                     "null_trip_distance", "null_fare_amount"], flags))
    stats = {"taxi_type": taxi_type, "batch_id": batch_id, "raw_rows": raw_n,
             "trusted_rows": trusted_n, "quarantined_rows": raw_n - trusted_n,
             "quarantine_reasons": reasons, "soft_flags": soft, "month_start": str(start), "month_end": str(end)}
    (tmp_t / "_stats.json").write_text(json.dumps(stats, indent=2))

    # swap into place (re-run of an unfinished batch replaces the old partial output, never appends)
    for tmp, final in ((tmp_t, trusted), (tmp_q, quar)):
        shutil.rmtree(final, ignore_errors=True)
        final.parent.mkdir(parents=True, exist_ok=True)
        tmp.rename(final)
    return stats
