# Common tasks. Run `make install` once, then `make build` or `make serve`.
PYTHON ?= .venv/bin/python
PORT ?= 8000

.PHONY: install build serve test clean

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

build:
	$(PYTHON) tools/build.py

serve: build
	$(PYTHON) -m http.server --directory site --bind 127.0.0.1 $(PORT)

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

clean:
	rm -rf site
