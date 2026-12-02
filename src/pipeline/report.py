"""Task 7 - report: cross-batch analysis built ONLY from batches that carry a _SUCCESS marker.
Outputs: outputs/*.csv|md|png, evidence/dq_report.{json,md}, sample_data/curated_sample.csv"""
import json
import duckdb
from .common import ROOT, path, batch_dir
from .check import marker_path


def _csv(con, sql, out):
    con.execute(f"COPY ({sql}) TO '{out}' (HEADER, DELIMITER ',')")


def build_report(cfg, run_id=None):
    out, ev, sample = ROOT / "outputs", path(cfg, "evidence"), ROOT / "sample_data"
    for d in (out, ev, sample):
        d.mkdir(parents=True, exist_ok=True)
    # 1) which batches are trustworthy? -> only those with a success marker
    ok, missing, markers = [], [], {}
    for t in cfg["types"]:
        for m in cfg["months"]:
            mp = marker_path(cfg, t, m)
            if mp.exists():
                ok.append((t, m)); markers[(t, m)] = json.loads(mp.read_text())
            else:
                missing.append((t, m))
    if not ok:
        print("report: no successful batches yet"); return
    complete = not missing
    con = duckdb.connect()
    files = ", ".join(f"'{batch_dir(cfg, 'curated', t, m)}/part-0.parquet'" for t, m in ok)
    con.execute(f"CREATE VIEW trips AS SELECT * FROM read_parquet([{files}])")

    # 2) main metric: valid trip records per type / month
    _csv(con, "SELECT taxi_type, batch_id AS month, count(*) AS trips FROM trips GROUP BY 1,2 ORDER BY 1,2",
         out / "trips_by_type_month.csv")
    by_type = con.execute("""SELECT taxi_type, count(*) AS trips, round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_pct,
        rank() OVER (ORDER BY count(*) DESC) AS rnk FROM trips GROUP BY 1 ORDER BY trips DESC""").fetchall()
    _csv(con, """SELECT taxi_type, count(*) AS trips, round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_pct,
        rank() OVER (ORDER BY count(*) DESC) AS rank FROM trips GROUP BY 1 ORDER BY trips DESC""", out / "trips_by_type.csv")
    # 3) alternative definitions (only where the field exists in the source)
    supp = con.execute("""SELECT taxi_type, sum(passenger_count) AS passengers, count(passenger_count) AS n_passenger_rows,
        round(sum(trip_distance)) AS total_distance, count(trip_distance) AS n_distance_rows,
        round(sum(trip_duration_min)/60.0) AS total_trip_hours
        FROM trips GROUP BY 1 ORDER BY 1""").fetchall()
    _csv(con, """SELECT taxi_type, sum(passenger_count) AS passengers, round(sum(trip_distance)) AS total_distance,
        round(sum(trip_duration_min)/60.0) AS total_trip_hours FROM trips GROUP BY 1 ORDER BY 1""", out / "alt_metrics_by_type.csv")
    tg = [r for r in by_type if r[0] in ("yellow", "green")]
    # 4) raw vs cleaned sensitivity (does cleaning change the winner?)
    raw = {}
    for (t, m), mk in markers.items():
        r = raw.setdefault(t, [0, 0]); r[0] += mk["raw_rows"]; r[1] += mk["trusted_rows"]
    raw_rank = sorted(raw, key=lambda t: -raw[t][0]); clean_rank = sorted(raw, key=lambda t: -raw[t][1])
    # 5) data-quality evidence
    dq = {"run_id": run_id, "complete": complete, "batches_ok": len(ok), "batches_expected": len(cfg["types"]) * len(cfg["months"]),
          "batches_missing": [f"{t}/{m}" for t, m in missing], "per_batch": [], "sensitivity": {
              "raw_ranking": raw_rank, "cleaned_ranking": clean_rank, "winner_changed": raw_rank[0] != clean_rank[0],
              "rows_removed_total": sum(v[0] - v[1] for v in raw.values())}}
    for (t, m), mk in sorted(markers.items()):
        st = json.loads((batch_dir(cfg, "trusted", t, m) / "_stats.json").read_text())
        dq["per_batch"].append({"taxi_type": t, "batch_id": m, "raw": st["raw_rows"], "trusted": st["trusted_rows"],
                                "quarantined": st["quarantined_rows"], "reasons": st["quarantine_reasons"],
                                "soft_flags": st["soft_flags"], "verify_checks_passed": all(mk["checks"].values())})
    (ev / "dq_report.json").write_text(json.dumps(dq, indent=2))
    lines = ["# Data quality report", f"batches verified: {dq['batches_ok']}/{dq['batches_expected']}"
             + ("" if complete else f"  (**INCOMPLETE** missing: {', '.join(dq['batches_missing'])})"), "",
             "| type | month | raw | trusted | quarantined | reasons | neg dist | zero dist | neg fare | null pax | verify |",
             "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|"]
    for b in dq["per_batch"]:
        f = b["soft_flags"]
        lines.append(f"| {b['taxi_type']} | {b['batch_id']} | {b['raw']:,} | {b['trusted']:,} | {b['quarantined']:,} | "
                     f"{b['reasons'] or '-'} | {f['negative_distance']:,} | {f['zero_distance']:,} | {f['negative_fare']:,} | "
                     f"{f['null_passenger_count']:,} | {'PASS' if b['verify_checks_passed'] else 'FAIL'} |")
    (ev / "dq_report.md").write_text("\n".join(lines) + "\n")
    # 6) answer + chart + sample
    w = by_type[0]
    L = ["# Answer: most used taxi type, first half of 2024", "",
         f"Status: **{'COMPLETE (24/24 batches verified)' if complete else 'PARTIAL — ' + str(len(ok)) + ' of ' + str(dq['batches_expected']) + ' batches'}**", "",
         "**Metric:** number of valid trip records (rows that pass the data-quality rules; see evidence/dq_report.md).", "",
         "| rank | taxi type | valid trips | share |", "|---:|---|---:|---:|"]
    L += [f"| {r[3]} | {r[0]} | {r[1]:,} | {r[2]}% |" for r in by_type]
    L += ["", f"**Result:** `{w[0]}` is the most used type ({w[1]:,} trips, {w[2]}%).", ""]
    if tg:
        L.append(f"Restricted to TLC street-hail taxis (yellow + green): `{tg[0][0]}` ({tg[0][1]:,} trips).")
    L += ["", "## Robustness",
          f"- Raw ranking: {raw_rank}  |  cleaned ranking: {clean_rank}  -> winner changed by cleaning: **{dq['sensitivity']['winner_changed']}** "
          f"({dq['sensitivity']['rows_removed_total']:,} rows quarantined).",
          "- Alternative definitions are in outputs/alt_metrics_by_type.csv. passenger_count exists only for yellow/green, "
          "distance for yellow/green/fhvhv, and fhv has neither, so only the trip-count metric compares all four types."]
    (out / "answer.md").write_text("\n".join(L) + "\n")
    _csv(con, "SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY taxi_type ORDER BY hash(pickup_ts, pu_location_id, do_location_id)) rn FROM trips) WHERE rn <= 1000",
         sample / "curated_sample.csv")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4))
        names = [r[0] for r in by_type]; vals = [r[1] / 1e6 for r in by_type]
        bars = ax.bar(names, vals, color="#2a6f97")
        for b, v in zip(bars, vals): ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,.1f}M", ha="center", va="bottom")
        ax.set_ylabel("valid trips (millions)"); ax.set_title("NYC taxi trips by type, Jan–Jun 2024" + ("" if complete else " (partial)"))
        ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig(out / "trips_by_type.png", dpi=150)
    except Exception as e:  # chart is optional; never fail the pipeline for it
        print("chart skipped:", e)
    print(f"report: {len(ok)}/{dq['batches_expected']} batches -> outputs/answer.md (winner={w[0]})")
