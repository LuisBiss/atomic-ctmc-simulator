# Load Test

Start the API:

```bash
make core
uvicorn api_python.main:app --host 127.0.0.1 --port 8000
```

Run 40 concurrent requests:

```bash
python scripts/load_test.py --requests 40 --concurrency 40
```

The script prints success count and latency summary.

## Resource-Limited Docker Run

Build the API image:

```bash
docker build -t atomic-ctmc-api .
```

Run it with approximate VPS-like limits:

```bash
docker run --rm --cpus=1 --memory=512m -p 8000:8000 atomic-ctmc-api
```

Then run the same load test from the host.

