"""Task 5 - curate: enrich trusted trips (zone lookup join + derived columns) -> curated Parquet.
Curated = consumer-ready: pickup_date/hour, duration, pickup/dropoff borough & zone."""
import shutil
import duckdb
from .common import batch_dir, path


def curate_batch(cfg, taxi_type, batch_id):
    src = batch_dir(cfg, "trusted", taxi_type, batch_id) / "part-0.parquet"
    zones = path(cfg, "raw") / "taxi_zone_lookup.csv"
    final = batch_dir(cfg, "curated", taxi_type, batch_id)
    tmp = final.with_name(final.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW z AS SELECT LocationID, Borough, Zone FROM read_csv('{zones}', header=true)")
    con.execute(f"""COPY (
        SELECT t.*, CAST(t.pickup_ts AS DATE) AS pickup_date, hour(t.pickup_ts) AS pickup_hour,
               date_diff('second', t.pickup_ts, t.dropoff_ts) / 60.0 AS trip_duration_min,
               pz.Borough AS pu_borough, pz.Zone AS pu_zone, dz.Borough AS do_borough, dz.Zone AS do_zone
        FROM read_parquet('{src}') t
        LEFT JOIN z pz ON t.pu_location_id = pz.LocationID
        LEFT JOIN z dz ON t.do_location_id = dz.LocationID
    ) TO '{tmp}/part-0.parquet' (FORMAT parquet, COMPRESSION zstd)""")
    n = con.execute(f"SELECT count(*) FROM read_parquet('{tmp}/part-0.parquet')").fetchone()[0]
    shutil.rmtree(final, ignore_errors=True); final.parent.mkdir(parents=True, exist_ok=True)
    tmp.rename(final)
    return {"curated_rows": n}
