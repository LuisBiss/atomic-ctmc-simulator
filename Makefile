.PHONY: core test-c test-python test run-api run-site load-test clean

PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python; fi)

core:
	$(MAKE) -C core_c

test-c:
	$(MAKE) -C core_c test

test-python:
	$(PYTHON) -m pytest tests

test: test-c test-python

run-api: core
	$(PYTHON) -m uvicorn api_python.main:app --reload

run-site:
	$(PYTHON) -m flask --app site_flask.app run --host 127.0.0.1 --port 5000

load-test:
	$(PYTHON) scripts/load_test.py

clean:
	$(MAKE) -C core_c clean
