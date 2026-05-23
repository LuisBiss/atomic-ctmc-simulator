#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass


DEFAULT_PAYLOAD = {
    "initial_neutrons": 1,
    "lambda_fission": 0.8,
    "lambda_absorption": 0.2,
    "lambda_escape": 0.1,
    "neutrons_per_fission": 2,
    "max_time": 10.0,
    "max_events": 100_000,
    "neutron_limit": 10_000,
    "max_points": 5_000,
}


@dataclass(frozen=True)
class Sample:
    ok: bool
    status: int | None
    elapsed_ms: float
    error: str | None = None


def post_json(url: str, payload: dict[str, object], timeout: float) -> Sample:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read()
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            return Sample(
                ok=200 <= response.status < 300,
                status=response.status,
                elapsed_ms=elapsed_ms,
            )
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return Sample(False, exc.code, elapsed_ms, exc.reason)
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return Sample(False, None, elapsed_ms, str(exc))


def percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = round((len(ordered) - 1) * percent)
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser(description="Local load test for /simulate.")
    parser.add_argument("--url", default="http://127.0.0.1:8000/simulate")
    parser.add_argument("--requests", type=int, default=40)
    parser.add_argument("--concurrency", type=int, default=40)
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()

    started = time.perf_counter()
    samples: list[Sample] = []
    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [
            executor.submit(post_json, args.url, DEFAULT_PAYLOAD, args.timeout)
            for _ in range(args.requests)
        ]
        for future in as_completed(futures):
            samples.append(future.result())

    total_elapsed = time.perf_counter() - started
    latencies = [sample.elapsed_ms for sample in samples]
    failures = [sample for sample in samples if not sample.ok]

    print(f"requests={len(samples)} concurrency={args.concurrency}")
    print(f"success={len(samples) - len(failures)} failures={len(failures)}")
    print(f"elapsed_s={total_elapsed:.3f}")
    if latencies:
        print(f"latency_avg_ms={statistics.fmean(latencies):.2f}")
        print(f"latency_p50_ms={percentile(latencies, 0.50):.2f}")
        print(f"latency_p95_ms={percentile(latencies, 0.95):.2f}")
        print(f"latency_max_ms={max(latencies):.2f}")
    if failures:
        print("failures:")
        for sample in failures[:10]:
            print(f"  status={sample.status} elapsed_ms={sample.elapsed_ms:.2f} error={sample.error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

