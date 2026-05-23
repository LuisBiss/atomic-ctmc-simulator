# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

A didactic CTMC/Gillespie simulator for a live 40-person presentation. The simulation models neutron chain reactions and returns whether a trajectory reaches `critical` (exponential growth) or `fizzle` (extinction). It is parameterized and contains no real nuclear calibration data.

## Build and Run Commands

```bash
# Compile the C shared library (required before running the API)
make core

# Set up Python environment
python -m venv .venv && source .venv/bin/activate
pip install -r api_python/requirements.txt

# Run the FastAPI simulation engine (port 8000)
make run-api

# Run the Flask presentation site (port 5000) — in a separate terminal
make run-site

# Run all tests
make test

# Run only C tests
make test-c

# Run only Python tests
make test-python

# Run load test (requires API running)
make load-test

# Clean compiled C artifacts
make clean
```

## Architecture: Three Layers

### 1. C Engine (`core_c/`)
`gillespie.c` / `gillespie.h` — compiled to `core_c/libgillespie.so`. The public API is two functions:
- `gillespie_run(const GillespieInput*, GillespieResult*)` — runs the simulation
- `gillespie_free_result(GillespieResult*)` — **must** be called after Python copies results, or memory leaks

The engine stores time-series data as two dynamically-allocated C arrays (`times[]`, `neutrons[]`). At each step it draws an exponential inter-event time and selects a reaction channel (fission/absorption/escape) proportional to their rates.

Hard stops (return codes): `fizzle=0`, `critical=1`, `max_time=2`, `max_events=3`, `max_points=4`. Engine errors (≥10) are separate from simulation outcomes and cause the API to return HTTP 500.

### 2. FastAPI Service (`api_python/`, port 8000)
`main.py` → `physics.py` → `gillespie_ctypes.py` → C library.

- `gillespie_ctypes.py` — `ctypes` wrapper; marshals `SimulationRequest` into `GillespieInput`, reads `GillespieResult`, then calls `gillespie_free_result`
- `physics.py` — derives `lambda_fission/absorption/escape` from physical parameters when the caller omits them (the fallback). Explicit rates always override derived rates.
- `schemas.py` — Pydantic models for request/response. `SimulationRequest` accepts either direct rates or physical parameters; both paths converge before the C call.
- `settings.py` — all tunable limits and defaults; controlled entirely via `ATOMIC_*` environment variables (no config files)

Endpoints: `GET /health`, `GET /limits`, `POST /simulate`.

### 3. Flask Site (`site_flask/`, port 5000)
A presentation-oriented UI that proxies `POST /simulate` to the FastAPI service. Contains three built-in presets (`fast_no_leakage`, `fast_with_leakage`, `manual_api_rates`). The Flask layer does no physics — it's a pure proxy with a Jinja2 template and SVG status assets.

CORS on the FastAPI side is configured via `CORS_ALLOW_ORIGINS` (defaults to `*`). The Flask site URL for the FastAPI backend is `ATOMIC_API_BASE_URL` (defaults to `http://127.0.0.1:8000`).

## Key Parameter Rules

- `lambda_fission + lambda_absorption + lambda_escape` must be > 0 (validated in `SimulationRequest`)
- Fission net effect: `N += (neutrons_per_fission - 1)` — the triggering neutron is consumed
- `neutrons_per_fission = 1` means the population is stable under pure fission
- If rates are omitted, `physics.py` derives them from `sigma_*`, `neutron_speed_cm_s`, and `N_u235`; `leakage_probability=0` means `lambda_escape=0`

## VPS Limits

All hard caps for the 40-user presentation are in `api_python/settings.py` and tunable via env vars:

```bash
export ATOMIC_DEFAULT_MAX_EVENTS=50000
export ATOMIC_DEFAULT_MAX_POINTS=2000
export ATOMIC_VPS_MAX_EVENTS=250000
export ATOMIC_VPS_MAX_POINTS=10000
export ATOMIC_VPS_REQUEST_WALL_TIME_LIMIT_SECONDS=1.5
```

## Pre-Presentation Checklist

```bash
make core && make test
make run-api        # verify http://127.0.0.1:8000/health → engine_loaded: true
make load-test      # expect success=40 failures=0
make run-site       # verify http://127.0.0.1:5000 reaches FastAPI
```
