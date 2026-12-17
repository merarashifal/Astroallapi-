"""
AstroAllAPI Staged Stress & Rate-Limit Load Test Harness
========================================================
Measures:
  - Stage A: Starter plan Burst (5/s) & RPM (120/min) enforcement accuracy
  - Stage B: API JSON throughput ramp (600 -> 3,000 RPM) + latency (P50/P95/P99) + single-key burst
  - Stage C: Controlled Vector PDF concurrency (30 -> 60 PDF/min) + concurrent JSON isolation impact

Safe by design: automatically stops ramping if 5xx/connection error rate exceeds threshold.
"""

import argparse
import asyncio
import json
import math
import statistics
import sys
import time
from collections import Counter
from typing import Any, Dict, List

import httpx

DEFAULT_PARAMS = {
    "dob": "25/12/1995",
    "tob": "12:00",
    "lat": "28.6139",
    "lon": "77.2090",
    "tz": "5.5",
    "lang": "en",
}


def pct(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, math.ceil((p / 100.0) * len(sorted_vals)) - 1))
    return round(sorted_vals[idx], 1)


async def fire_one(
    client: httpx.AsyncClient,
    url: str,
    params: Dict[str, Any],
    api_key: str,
    results: List[Dict[str, Any]],
) -> None:
    req_params = {**params, "api_key": api_key}
    t0 = time.perf_counter()
    try:
        resp = await client.get(url, params=req_params)
        ms = (time.perf_counter() - t0) * 1000.0
        results.append(
            {
                "status": resp.status_code,
                "ms": ms,
                "bytes": len(resp.content),
                "rl_rem": resp.headers.get("x-ratelimit-remaining", ""),
                "err": "",
            }
        )
    except Exception as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        results.append({"status": 0, "ms": ms, "bytes": 0, "rl_rem": "", "err": type(exc).__name__})


async def run_paced_wave(
    client: httpx.AsyncClient,
    base_url: str,
    path: str,
    keys: List[str],
    target_rps: float,
    duration_sec: float,
    extra_params: Dict[str, Any] = None,
    label: str = "",
) -> Dict[str, Any]:
    total_reqs = max(1, int(round(target_rps * duration_sec)))
    url = base_url.rstrip("/") + path
    params = {**DEFAULT_PARAMS, **(extra_params or {})}
    results: List[Dict[str, Any]] = []
    tasks = []
    t_start = time.perf_counter()

    for i in range(total_reqs):
        due = t_start + (i / target_rps)
        delay = due - time.perf_counter()
        if delay > 0:
            await asyncio.sleep(delay)
        key = keys[i % len(keys)]
        tasks.append(asyncio.create_task(fire_one(client, url, params, key, results)))

    await asyncio.gather(*tasks)
    elapsed = max(0.001, time.perf_counter() - t_start)

    codes = Counter(r["status"] for r in results)
    ok_ms = sorted(r["ms"] for r in results if r["status"] == 200)
    all_ms = sorted(r["ms"] for r in results)
    errs_5xx = sum(cnt for code, cnt in codes.items() if code == 0 or code >= 500)
    err_types = Counter(r["err"] for r in results if r["err"])

    summary = {
        "label": label or f"{path} @ {target_rps} req/s",
        "target_rps": target_rps,
        "target_rpm": round(target_rps * 60),
        "sent": len(results),
        "elapsed_s": round(elapsed, 2),
        "achieved_rps": round(len(results) / elapsed, 2),
        "achieved_rpm": round((len(results) / elapsed) * 60, 1),
        "status_counts": dict(codes),
        "ok_200": codes.get(200, 0),
        "rate_429": codes.get(429, 0),
        "err_5xx_or_net": errs_5xx,
        "err_pct": round((errs_5xx / max(1, len(results))) * 100.0, 2),
        "err_types": dict(err_types),
        "p50_ms": pct(ok_ms or all_ms, 50),
        "p95_ms": pct(ok_ms or all_ms, 95),
        "p99_ms": pct(ok_ms or all_ms, 99),
        "max_ms": round(max(all_ms), 1) if all_ms else 0.0,
        "avg_ms": round(statistics.mean(ok_ms or all_ms), 1) if all_ms else 0.0,
    }
    print(json.dumps(summary), flush=True)
    return summary


async def run_instant_burst(
    client: httpx.AsyncClient,
    base_url: str,
    path: str,
    api_key: str,
    count: int,
    label: str,
) -> Dict[str, Any]:
    url = base_url.rstrip("/") + path
    results: List[Dict[str, Any]] = []
    t0 = time.perf_counter()
    await asyncio.gather(
        *[fire_one(client, url, DEFAULT_PARAMS, api_key, results) for _ in range(count)]
    )
    elapsed = max(0.001, time.perf_counter() - t0)
    codes = Counter(r["status"] for r in results)
    all_ms = sorted(r["ms"] for r in results)
    summary = {
        "label": label,
        "sent": count,
        "elapsed_s": round(elapsed, 2),
        "status_counts": dict(codes),
        "ok_200": codes.get(200, 0),
        "rate_429": codes.get(429, 0),
        "err_5xx_or_net": sum(cnt for code, cnt in codes.items() if code == 0 or code >= 500),
        "p50_ms": pct(all_ms, 50),
        "p95_ms": pct(all_ms, 95),
        "max_ms": round(max(all_ms), 1) if all_ms else 0.0,
    }
    print(json.dumps(summary), flush=True)
    return summary


async def main_async(args: argparse.Namespace) -> int:
    limits = httpx.Limits(max_connections=250, max_keepalive_connections=120)
    async with httpx.AsyncClient(limits=limits, timeout=90.0) as client:
        # Quick smoke check first
        smoke_key = args.scale_keys[0] if args.scale_keys else args.starter_key
        if not smoke_key:
            print("No API keys supplied", file=sys.stderr)
            return 2

        if args.starter_key:
            print("=== STAGE A: STARTER RATE LIMIT ACCURACY (5/s burst, 120 RPM) ===", flush=True)
            await run_instant_burst(
                client, args.base_url, "/v3-json/panchang/panchang", args.starter_key, 10,
                "Stage A1: Starter 10-req simultaneous burst (limit 5/sec)",
            )
            await asyncio.sleep(2.2)
            # Send 130 requests at 4.3 req/sec (~30s) -> stays under 5/s burst so exact 120 RPM kicks in
            await run_paced_wave(
                client, args.base_url, "/v3-json/panchang/panchang", [args.starter_key],
                target_rps=4.3, duration_sec=30.3,
                label="Stage A2: Starter 130 calls @ 4.3 req/s (~30s) -> checks 120 RPM cap",
            )

        if args.scale_keys:
            print("=== STAGE B: LIGHT & HEAVY JSON THROUGHPUT RAMP ===", flush=True)
            for rps in [10, 20, 35, 50]:
                res = await run_paced_wave(
                    client, args.base_url, "/v3-json/panchang/panchang", args.scale_keys,
                    target_rps=rps, duration_sec=args.step_sec,
                    label=f"Stage B-Light: /panchang @ {rps} req/s ({rps*60} RPM)",
                )
                if res["err_pct"] > 5.0:
                    print("STOPPING_RAMP: error rate exceeded 5%", flush=True)
                    break
                await asyncio.sleep(1.5)

            for path_label, path in [
                ("Medium /planet-details", "/v3-json/horoscope/planet-details"),
                ("Heavy /maha-dasha", "/v3-json/dashas/maha-dasha"),
            ]:
                for rps in [10, 20]:
                    res = await run_paced_wave(
                        client, args.base_url, path, args.scale_keys,
                        target_rps=rps, duration_sec=args.step_sec,
                        label=f"Stage B-{path_label} @ {rps} req/s ({rps*60} RPM)",
                    )
                    if res["err_pct"] > 5.0:
                        break
                    await asyncio.sleep(1.5)

            print("=== STAGE B-BURST: SINGLE-KEY 45-CONCURRENT BURST (SCALE 40/s) ===", flush=True)
            await run_instant_burst(
                client, args.base_url, "/v3-json/panchang/panchang", args.scale_keys[0], 45,
                "Stage B-Burst: 1 Scale key 45 simultaneous hits (limit 40/sec)",
            )
            await asyncio.sleep(2.0)

        if args.run_pdf and args.scale_keys:
            print("=== STAGE C: VECTOR PDF CONCURRENCY + JSON ISOLATION ===", flush=True)
            for pdf_rps, lbl in [(0.5, "30 PDF/min"), (1.0, "60 PDF/min")]:
                pdf_task = asyncio.create_task(
                    run_paced_wave(
                        client, args.base_url, "/v3-json/pdf/basic-horoscope", args.scale_keys,
                        target_rps=pdf_rps, duration_sec=20.0,
                        extra_params={"output_type": "json", "name": "StressProbe", "place": "Delhi"},
                        label=f"Stage C-PDF: /pdf/basic-horoscope @ {lbl}",
                    )
                )
                json_bg_task = asyncio.create_task(
                    run_paced_wave(
                        client, args.base_url, "/v3-json/panchang/panchang", args.scale_keys,
                        target_rps=5.0, duration_sec=20.0,
                        label=f"Stage C-JSON-BG: /panchang @ 5 req/s alongside {lbl}",
                    )
                )
                await asyncio.gather(pdf_task, json_bg_task)
                await asyncio.sleep(2.0)

    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="AstroAllAPI staged stress & load tester")
    ap.add_argument("--base-url", default="https://api.astroallapi.com")
    ap.add_argument("--starter-key", default="")
    ap.add_argument("--scale-keys", nargs="*", default=[])
    ap.add_argument("--step-sec", type=float, default=15.0)
    ap.add_argument("--run-pdf", action="store_true")
    args = ap.parse_args()
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    raise SystemExit(main())
