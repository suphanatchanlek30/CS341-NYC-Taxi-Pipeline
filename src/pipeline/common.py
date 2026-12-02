"""Shared helpers: config, paths, structured run log."""
import json, datetime as dt
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(name="pipeline.yml"):
    return yaml.safe_load((ROOT / "config" / name).read_text())


def path(cfg, key):
    return ROOT / cfg["paths"][key]


def batch_dir(cfg, zone, taxi_type, batch_id):
    """Hive-style partition dir, e.g. warehouse/trusted/taxi_type=yellow/batch_id=2024-01"""
    return path(cfg, zone) / f"taxi_type={taxi_type}" / f"batch_id={batch_id}"


def raw_file(cfg, taxi_type, batch_id):
    return path(cfg, "raw") / f"{taxi_type}_tripdata_{batch_id}.parquet"


def month_bounds(batch_id):
    y, m = map(int, batch_id.split("-"))
    start = dt.datetime(y, m, 1)
    end = dt.datetime(y + (m == 12), m % 12 + 1, 1)
    return start, end


def log_event(cfg, run_id, task, status, **fields):
    """Append one JSON line per task event -> evidence/run_log_<run_id>.jsonl"""
    ev = path(cfg, "evidence")
    ev.mkdir(parents=True, exist_ok=True)
    rec = {"ts": dt.datetime.now().isoformat(timespec="seconds"),
           "run_id": run_id, "task": task, "status": status, **fields}
    with open(ev / f"run_log_{run_id}.jsonl", "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    print(f"[{rec['ts']}] {task:<10} {status:<10} " +
          " ".join(f"{k}={v}" for k, v in fields.items()))
    return rec
