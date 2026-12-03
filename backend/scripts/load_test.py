#!/usr/bin/env python3
"""
BugFlow Simple Concurrency Test (Milestone 4, Day 2, Step 3).

Uses ONLY the Python standard library:
  - urllib.request, urllib.error
  - concurrent.futures (ThreadPoolExecutor)
  - threading
  - time, json, os, sys, pathlib, argparse, math

Performs read-only concurrent testing against a running BugFlow server:
  1. Authenticates as seed Developer (riley.chen@example.org) via POST /api/auth/login/.
  2. Sends concurrent GET requests to /api/issues/ and /api/sprints/ with 20 workers.
  3. Records: requests sent, success rate (HTTP 200), failures with status codes,
     average, p95, and max response time in ms.
"""

import argparse
import concurrent.futures
import json
import math
import os
from pathlib import Path
import sys
import threading
import time
import urllib.error
import urllib.request


def resolve_demo_password(cli_password=None):
    """Resolve demo password from CLI arg, environment variable, or .env file without printing it."""
    if cli_password:
        return cli_password
    if "DEMO_PASSWORD" in os.environ:
        return os.environ["DEMO_PASSWORD"]

    # Search for .env in backend/ or repository root
    script_dir = Path(__file__).resolve().parent
    search_dirs = [script_dir, script_dir.parent, script_dir.parent.parent]
    for d in search_dirs:
        env_file = d / ".env"
        if env_file.is_file():
            try:
                with open(env_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("DEMO_PASSWORD=") and not line.startswith("#"):
                            val = line.split("=", 1)[1].strip()
                            if (val.startswith('"') and val.endswith('"')) or (
                                val.startswith("'") and val.endswith("'")
                            ):
                                val = val[1:-1]
                            return val
            except Exception:
                pass
    return "demo1234"


def authenticate(base_url, email, password):
    """
    Log in as seed Developer via POST /api/auth/login/.
    Returns (access_token, user_info_dict).
    """
    login_url = f"{base_url.rstrip('/')}/api/auth/login/"
    payload = json.dumps({"email": email, "password": password}).encode("utf-8")
    req = urllib.request.Request(
        login_url,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            access_token = data.get("access")
            user = data.get("user", {})
            return access_token, user
    except urllib.error.HTTPError as exc:
        err_msg = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Login failed (HTTP {exc.code}): {err_msg}") from exc
    except Exception as exc:
        raise RuntimeError(f"Connection to {login_url} failed: {exc}") from exc


def fetch_endpoint(url, token, timeout=30.0):
    """
    Execute a single read-only GET request and measure its latency in milliseconds.
    Returns a dict: {'status': status_code_or_str, 'latency_ms': float, 'error': str_or_none}
    """
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "BugFlow-ConcurrencyTest/1.0",
        },
        method="GET",
    )

    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _ = resp.read()  # Ensure full transfer
            latency_ms = (time.perf_counter() - t0) * 1000.0
            return {"status": resp.status, "latency_ms": latency_ms, "error": None}
    except urllib.error.HTTPError as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        _ = exc.read()
        return {"status": exc.code, "latency_ms": latency_ms, "error": exc.reason}
    except urllib.error.URLError as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return {"status": "URLError", "latency_ms": latency_ms, "error": str(exc.reason)}
    except Exception as exc:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return {"status": "Error", "latency_ms": latency_ms, "error": str(exc)}


def calculate_metrics(results):
    """Calculate aggregate statistics from a list of result dicts."""
    total = len(results)
    if total == 0:
        return {
            "total": 0,
            "success_count": 0,
            "success_rate": 0.0,
            "failures": {},
            "avg_ms": 0.0,
            "p95_ms": 0.0,
            "max_ms": 0.0,
            "min_ms": 0.0,
        }

    success_count = sum(1 for r in results if r["status"] == 200)
    success_rate = (success_count / total) * 100.0

    failures = {}
    for r in results:
        status = r["status"]
        if status != 200:
            failures[status] = failures.get(status, 0) + 1

    latencies = [r["latency_ms"] for r in results]
    latencies.sort()

    avg_ms = sum(latencies) / total
    min_ms = latencies[0]
    max_ms = latencies[-1]

    # Nearest rank p95
    p95_index = max(0, min(total - 1, math.ceil(0.95 * total) - 1))
    p95_ms = latencies[p95_index]

    return {
        "total": total,
        "success_count": success_count,
        "success_rate": success_rate,
        "failures": failures,
        "avg_ms": avg_ms,
        "p95_ms": p95_ms,
        "max_ms": max_ms,
        "min_ms": min_ms,
    }


def run_benchmark(name, url, token, num_requests, concurrency, timeout=30.0):
    """Run concurrent requests against a target URL using ThreadPoolExecutor."""
    print(f"\n--- Testing: {name} ---")
    print(f"Target URL:    {url}")
    print(f"Total Requests: {num_requests}")
    print(f"Concurrency:   {concurrency} workers")

    wall_start = time.perf_counter()
    results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(fetch_endpoint, url, token, timeout) for _ in range(num_requests)]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    wall_elapsed = time.perf_counter() - wall_start
    metrics = calculate_metrics(results)
    metrics["name"] = name
    metrics["url"] = url
    metrics["wall_seconds"] = wall_elapsed
    metrics["rps"] = (num_requests / wall_elapsed) if wall_elapsed > 0 else 0.0

    print(f"Completed in:  {wall_elapsed:.2f} s ({metrics['rps']:.1f} req/s)")
    print(f"Requests Sent: {metrics['total']}")
    print(f"Success Rate:  {metrics['success_rate']:.1f}% ({metrics['success_count']}/{metrics['total']} HTTP 200)")
    if metrics["failures"]:
        print(f"Failures:      {metrics['failures']}")
    else:
        print("Failures:      None (0)")
    print(f"Latency Avg:   {metrics['avg_ms']:.2f} ms")
    print(f"Latency p95:   {metrics['p95_ms']:.2f} ms")
    print(f"Latency Min:   {metrics['min_ms']:.2f} ms")
    print(f"Latency Max:   {metrics['max_ms']:.2f} ms")

    return metrics, results


def run_mixed_benchmark(endpoints, token, num_requests, concurrency, timeout=30.0):
    """Run concurrent requests alternating across multiple endpoints."""
    print(f"\n--- Testing: Combined / Mixed Concurrency ({len(endpoints)} endpoints) ---")
    print(f"Total Requests: {num_requests} ({num_requests // len(endpoints)} per endpoint)")
    print(f"Concurrency:   {concurrency} workers")

    wall_start = time.perf_counter()
    results = []

    url_cycle = [endpoints[i % len(endpoints)][1] for i in range(num_requests)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(fetch_endpoint, url, token, timeout) for url in url_cycle]
        for f in concurrent.futures.as_completed(futures):
            results.append(f.result())

    wall_elapsed = time.perf_counter() - wall_start
    metrics = calculate_metrics(results)
    metrics["name"] = "Combined (Issues + Sprints)"
    metrics["url"] = "Mixed: /api/issues/ & /api/sprints/"
    metrics["wall_seconds"] = wall_elapsed
    metrics["rps"] = (num_requests / wall_elapsed) if wall_elapsed > 0 else 0.0

    print(f"Completed in:  {wall_elapsed:.2f} s ({metrics['rps']:.1f} req/s)")
    print(f"Requests Sent: {metrics['total']}")
    print(f"Success Rate:  {metrics['success_rate']:.1f}% ({metrics['success_count']}/{metrics['total']} HTTP 200)")
    if metrics["failures"]:
        print(f"Failures:      {metrics['failures']}")
    else:
        print("Failures:      None (0)")
    print(f"Latency Avg:   {metrics['avg_ms']:.2f} ms")
    print(f"Latency p95:   {metrics['p95_ms']:.2f} ms")
    print(f"Latency Min:   {metrics['min_ms']:.2f} ms")
    print(f"Latency Max:   {metrics['max_ms']:.2f} ms")

    return metrics, results


def main():
    parser = argparse.ArgumentParser(
        description="BugFlow Concurrency Test (Milestone 4, Day 2, Step 3)"
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="Base URL of running BugFlow server (default: http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--requests",
        type=int,
        default=200,
        help="Number of GET requests per endpoint run (default: 200)",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=20,
        help="Number of concurrent worker threads (default: 20)",
    )
    parser.add_argument(
        "--email",
        default="riley.chen@example.org",
        help="Email of seed Developer to log in as (default: riley.chen@example.org)",
    )
    parser.add_argument(
        "--password",
        default=None,
        help="Password for user (defaults to DEMO_PASSWORD from environment or .env)",
    )

    args = parser.parse_args()

    password = resolve_demo_password(args.password)
    base_url = args.base_url.rstrip("/")

    print("=" * 65)
    print(" BugFlow Concurrency Load Test")
    print(" Milestone 4, Day 2, Step 3")
    print("=" * 65)
    print(f"Target Host:     {base_url}")
    print(f"Seed User:       {args.email} (Developer)")
    print(f"Requests/Target: {args.requests}")
    print(f"Concurrency:     {args.concurrency} worker threads")
    print("Read-only mode:  YES (GET requests only; no state mutated)")
    print("-" * 65)

    # Step 1: Login
    print(f"Authenticating as {args.email} via {base_url}/api/auth/login/...")
    try:
        token, user_info = authenticate(base_url, args.email, password)
        role = user_info.get("role", "UNKNOWN")
        name = user_info.get("name", "Unknown")
        print(f"Authentication SUCCESS! Authenticated as: {name} (Role: {role})")
    except Exception as exc:
        print(f"AUTHENTICATION ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    # Step 2: Target endpoints for Developer
    issues_url = f"{base_url}/api/issues/"
    sprints_url = f"{base_url}/api/sprints/"

    all_metrics = []

    # Run 1: /api/issues/ (200 requests with 20 workers)
    metrics_issues, _ = run_benchmark(
        name="Issues List (/api/issues/)",
        url=issues_url,
        token=token,
        num_requests=args.requests,
        concurrency=args.concurrency,
    )
    all_metrics.append(metrics_issues)

    # Run 2: /api/sprints/ (200 requests with 20 workers)
    metrics_sprints, _ = run_benchmark(
        name="Sprints List (/api/sprints/)",
        url=sprints_url,
        token=token,
        num_requests=args.requests,
        concurrency=args.concurrency,
    )
    all_metrics.append(metrics_sprints)

    # Run 3: Mixed workload (200 requests alternating between /api/issues/ and /api/sprints/)
    metrics_mixed, _ = run_mixed_benchmark(
        endpoints=[("Issues List", issues_url), ("Sprints List", sprints_url)],
        token=token,
        num_requests=args.requests,
        concurrency=args.concurrency,
    )
    all_metrics.append(metrics_mixed)

    # Summary Table
    print("\n" + "=" * 65)
    print(" SUMMARY TABLE")
    print("=" * 65)
    header = f"{'Endpoint / Workload':<32} | {'Reqs':<5} | {'Success':<8} | {'Avg (ms)':<9} | {'p95 (ms)':<9} | {'Max (ms)':<9} | {'Failures'}"
    print(header)
    print("-" * len(header))
    for m in all_metrics:
        fails = str(m["failures"]) if m["failures"] else "0"
        print(
            f"{m['name']:<32} | {m['total']:<5} | {m['success_rate']:>6.1f}%  | {m['avg_ms']:>8.2f}  | {m['p95_ms']:>8.2f}  | {m['max_ms']:>8.2f}  | {fails}"
        )
    print("=" * 65)


if __name__ == "__main__":
    main()
