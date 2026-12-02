PY := .venv/bin/python
export PYTHONPATH := src

setup:            ## create venv + install deps
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
run:              ## full pipeline: 4 types x 6 months (skips verified batches)
	$(PY) -m pipeline.cli run
rerun: run        ## same command; proves idempotency (everything SKIPPED)
force:            ## reprocess everything on purpose
	$(PY) -m pipeline.cli run --force
report:           ## rebuild answer/DQ report from verified batches only
	$(PY) -m pipeline.cli report
test:
	.venv/bin/pytest -q
diagram:
	$(PY) docs/make_diagram.py
.PHONY: setup run rerun force report test diagram
