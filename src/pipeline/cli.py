"""CLI: python -m pipeline.cli run [--month 2024-01] [--type yellow] [--force]
Stages: check -> ingest -> validate -> transform -> curate -> verify (+ report)"""
import argparse, uuid, shutil, datetime as dt
from .common import load_config, log_event, batch_dir
from .check import check_batch
from .ingest import ingest_batch, ingest_zone_lookup
from .validate import validate_file
from .transform import transform_batch
from .curate import curate_batch
from .verify import verify_batch
from .report import build_report


def run_batch(cfg, run_id, taxi_type, batch_id, force=False):
    tag = {"taxi_type": taxi_type, "batch_id": batch_id}
    state, _ = check_batch(cfg, taxi_type, batch_id)
    if state == "ALREADY_PROCESSED" and not force:
        log_event(cfg, run_id, "check", "SKIPPED", reason="ALREADY_PROCESSED", **tag)
        return "SKIPPED"
    if force:
        for z in ("trusted", "quarantine", "curated"):
            shutil.rmtree(batch_dir(cfg, z, taxi_type, batch_id), ignore_errors=True)
    log_event(cfg, run_id, "check", "OK", state=state, **tag)

    action, info = ingest_batch(cfg, taxi_type, batch_id)
    log_event(cfg, run_id, "ingest", "OK", action=action, bytes=info["bytes"], **tag)

    ok, d = validate_file(cfg, taxi_type, batch_id)
    log_event(cfg, run_id, "validate", "PASS" if ok else "FAIL", **d, **tag)
    if not ok:
        return "FAILED_VALIDATION"

    s = transform_batch(cfg, taxi_type, batch_id)
    log_event(cfg, run_id, "transform", "OK", **s)

    cs = curate_batch(cfg, taxi_type, batch_id)
    log_event(cfg, run_id, "curate", "OK", **cs, **tag)

    ok, d = verify_batch(cfg, taxi_type, batch_id)
    log_event(cfg, run_id, "verify", "PASS" if ok else "FAIL", **d, **tag)
    return "SUCCESS" if ok else "FAILED_VERIFY"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["run", "report"])
    ap.add_argument("--month"); ap.add_argument("--type"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    run_id = dt.datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:4]
    if a.command == "report":
        build_report(cfg); return
    ingest_zone_lookup(cfg)
    results = {}
    for t in ([a.type] if a.type else cfg["types"]):
        for m in ([a.month] if a.month else cfg["months"]):
            results[(t, m)] = run_batch(cfg, run_id, t, m, a.force)
    print("\nSUMMARY", run_id)
    for k, v in results.items():
        print(" ", *k, v)
    build_report(cfg, run_id)


if __name__ == "__main__":
    main()
