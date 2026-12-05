# Common tasks. Run `make install` once, then `make build` or `make serve`.
PYTHON ?= .venv/bin/python
PORT ?= 8000

.PHONY: install build serve test e2e check clean

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

build:
	$(PYTHON) tools/build.py

serve: build
	$(PYTHON) -m http.server --directory site --bind 127.0.0.1 $(PORT)

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

# Browser tests. Needs Node 18+: `npm ci && npx playwright install chromium` once.
e2e: build
	node tests/e2e/run.js

check: test e2e

clean:
	rm -rf site tests/e2e/screenshots
