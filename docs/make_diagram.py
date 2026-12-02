"""Render docs/pipeline_diagram.png (no external tools needed). Run: make diagram"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

W, H = 1.45, 1.1
X = lambda i: 0.2 + 1.65 * i
fig, ax = plt.subplots(figsize=(14, 5.6)); ax.axis("off"); ax.set_xlim(0, 13.6); ax.set_ylim(0, 5.6)
def box(i, y, t, c="#dbe9f4"):
    ax.add_patch(FancyBboxPatch((X(i), y), W, H, boxstyle="round,pad=0.04", fc=c, ec="#2a6f97"))
    ax.text(X(i) + W / 2, y + H / 2, t, ha="center", va="center", fontsize=8.3)
def arr(x1, y1, x2, y2, c="#333"):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="->", color=c))
TOP, BOT = 3.5, 0.5
box(0, TOP, "TLC source\n24 Parquet\n+ zone CSV", "#f3e9d2")
box(1, TOP, "1 check_batch\n_SUCCESS\nexists?")
box(2, TOP, "2 ingest\natomic download\nsize + sha256")
box(3, TOP, "3 validate\nfile-level gate\nPASS / FAIL")
box(4, TOP, "4 transform\nschema mapping\nrecord rules")
box(5, TOP, "5 curate\nzone join\nderived cols")
box(6, TOP, "6 verify\n8 checks, then\n_SUCCESS.json", "#d9ecd0")
box(7, TOP, "7 report\nanswer, charts,\nDQ report", "#d9ecd0")
for i in range(7): arr(X(i) + W, TOP + H / 2, X(i + 1), TOP + H / 2)
box(2, BOT, "data/raw\nimmutable source", "#eeeeee")
box(4, BOT, "data/quarantine\nrejected + reason", "#f6d5d5")
box(5, BOT, "warehouse/trusted\ncentral schema", "#eeeeee")
box(6, BOT, "warehouse/curated\nanalysis-ready", "#eeeeee")
arr(X(2) + W / 2, TOP, X(2) + W / 2, BOT + H)                     # ingest -> raw
arr(X(4) + 0.3, TOP, X(4) + 0.3, BOT + H)                          # transform -> quarantine
arr(X(4) + W - 0.2, TOP, X(5) + 0.2, BOT + H)                      # transform -> trusted
arr(X(5) + W - 0.2, BOT + H, X(5) + W - 0.2, TOP, "#2a6f97")       # trusted -> curate (read)
arr(X(5) + W - 0.1, TOP, X(6) + 0.2, BOT + H)                      # curate -> curated
arr(X(6) + W / 2, BOT + H, X(6) + W / 2, TOP, "#2a6f97")           # curated -> verify (read)
arr(X(6) + W - 0.1, BOT + H, X(7) + 0.3, TOP, "#2a6f97")           # curated -> report (read)
ax.text(X(1) + W / 2, TOP - 0.35, "already done\n→ SKIPPED", ha="center", fontsize=8, color="#a33")
ax.text(X(3) + W / 2, TOP - 0.35, "FAIL →\nFAILED_VALIDATION", ha="center", fontsize=8, color="#a33")
ax.text(6.8, 0.05, "verify fail → no marker → batch stays NEW and is reprocessed on next run", fontsize=8, color="#a33", ha="center")
ax.set_title("NYC Taxi batch pipeline — one batch = one taxi type × one month (blue arrows = read)", fontsize=11)
fig.savefig("docs/pipeline_diagram.png", dpi=150, bbox_inches="tight")
