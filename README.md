# Atomic CTMC Simulator

Didactic CTMC/Gillespie simulator for branching neutron-population demos. The C engine is generic and parameterized: it does not embed physical nuclear constants or calibration presets.

## Layout

- `core_c/`: Gillespie engine, C headers, shared-library build, and C smoke tests.
- `api_python/`: FastAPI service and `ctypes` wrapper for `libgillespie.so`.
- `frontend/`: Minimal HTML client with Chart.js visualization.
- `docs/`: Build, API, and load-test notes.
- `scripts/`: Local load-test utility.
- `tests/`: Python API tests.

## Quick Start

```bash
make core
python -m venv .venv
source .venv/bin/activate
pip install -r api_python/requirements.txt
uvicorn api_python.main:app --reload
```

Then open `frontend/index.html` or call the API directly:

```bash
curl -X POST http://127.0.0.1:8000/simulate \
  -H 'Content-Type: application/json' \
  -d '{
    "initial_neutrons": 1,
    "lambda_fission": 0.8,
    "lambda_absorption": 0.2,
    "lambda_escape": 0.1,
    "neutrons_per_fission": 2
  }'
```

## Validation

```bash
make test-c
.venv/bin/python -m pytest tests
.venv/bin/python scripts/load_test.py --requests 40 --concurrency 40
```

See `docs/api.md`, `docs/build.md`, and `docs/load_test.md` for details.

## Local Flask Site

With the FastAPI service running on `http://127.0.0.1:8000`, start the Flask site:

```bash
make run-site
```

Then open:

```text
http://127.0.0.1:5000
```

The Flask site proxies requests to FastAPI via `ATOMIC_API_BASE_URL`, defaulting to `http://127.0.0.1:8000`.
