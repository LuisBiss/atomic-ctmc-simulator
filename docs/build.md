# Build

## C Shared Library

Build the C engine from the repository root:

```bash
make core
```

Or directly:

```bash
make -C core_c clean
make -C core_c
make -C core_c test
```

The build emits `core_c/libgillespie.so`. The API loads that path by default. To use a different location:

```bash
export GILLESPIE_LIB_PATH=/absolute/path/to/libgillespie.so
```

## Python API

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r api_python/requirements.txt
uvicorn api_python.main:app --reload
```

Check service state:

```bash
curl http://127.0.0.1:8000/health
```

If `engine_loaded` is false, build `core_c/libgillespie.so` or set `GILLESPIE_LIB_PATH`.

