PY = .venv/bin/python
SOLID = .venv/bin/solid
REVISION ?= $(shell git rev-parse HEAD)
OUT ?= runs/$(REVISION)
.PHONY: bootstrap demo test acceptance verify release

bootstrap:
	uv sync --locked

demo:
	$(SOLID) serve

test:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	$(PY) -m pytest -q

acceptance:
	mkdir -p "$(OUT)"
	$(SOLID) acceptance --revision "$(REVISION)" --out "$(OUT)/campaign.json"

verify:
	$(SOLID) replay "$(OUT)/campaign.json" --revision "$(REVISION)"

release:
	$(PY) scripts/release.py "$(OUT)" "$(REVISION)"
