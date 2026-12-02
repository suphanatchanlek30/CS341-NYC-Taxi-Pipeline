"""Task 3 - validate: file-level gate (PASS/FAIL). Record-level rules are applied in transform."""
import duckdb
from .common import load_config, raw_file

SOURCE_COLS = None  # filled lazily from schema_mapping.yml


def required_source_columns(taxi_type):
    """Columns the schema mapping needs from the source (non-null mapping entries)."""
    mapping = load_config("schema_mapping.yml")["types"][taxi_type]
    return [v for v in mapping.values() if v]


def validate_file(cfg, taxi_type, batch_id):
    """Returns (ok, details). FAIL stops the whole batch (arrival != acceptance)."""
    f = raw_file(cfg, taxi_type, batch_id)
    d = {"checks": {}}
    d["checks"]["file_exists"] = f.exists() and f.stat().st_size > 0
    if not d["checks"]["file_exists"]:
        return False, d
    con = duckdb.connect()
    try:
        cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").fetchall()]
        d["checks"]["readable_parquet"] = True
    except Exception as e:  # corrupt / not parquet
        d["checks"]["readable_parquet"] = False
        d["error"] = str(e)[:200]
        return False, d
    missing = [c for c in required_source_columns(taxi_type) if c not in cols]
    d["checks"]["expected_columns_present"] = not missing
    d["missing_columns"] = missing
    n = con.execute(f"SELECT count(*) FROM read_parquet('{f}')").fetchone()[0]
    d["row_count"] = n
    d["checks"]["row_count_gt_0"] = n > 0
    return all(d["checks"].values()), d
