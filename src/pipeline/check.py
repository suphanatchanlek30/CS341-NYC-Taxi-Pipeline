"""Task 1 - check_batch: has this logical batch already completed successfully?"""
import json
from .common import batch_dir


def marker_path(cfg, taxi_type, batch_id):
    # _SUCCESS.json is written by verify (the LAST step) inside the trusted partition
    return batch_dir(cfg, "trusted", taxi_type, batch_id) / "_SUCCESS.json"


def check_batch(cfg, taxi_type, batch_id):
    m = marker_path(cfg, taxi_type, batch_id)
    if m.exists():
        return "ALREADY_PROCESSED", json.loads(m.read_text())
    return "NEW", None
