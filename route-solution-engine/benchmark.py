"""Time real HTTP requests to a running local server using checked-in fixtures."""

import argparse
import json
from pathlib import Path
import statistics
from time import perf_counter
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    results = []
    cases = [("reachable", "solved"), ("unreachable", "no_solution"), ("two-start", "solved"), ("sample-wall", "solved")]
    for name, expected in cases:
        fixture = Path(__file__).parent / "fixtures" / f"{name}.json"
        if name == "sample-wall":
            sample = Path(__file__).resolve().parents[1] / "web-client/public/fixtures/sample-holds.json"
            holds = [hold for hold in json.loads(sample.read_text())["holds"] if hold["color"] == "yellow"]
            data = json.dumps({"holds": holds, "start_ids": ["h1"], "finish_id": "h6"}).encode()
        else:
            data = fixture.read_bytes()
        durations = []
        for _ in range(args.runs):
            request = Request(f"{args.url.rstrip('/')}/api/routes/solve", data=data, headers={"Content-Type": "application/json"})
            started = perf_counter()
            with urlopen(request, timeout=10) as response:
                body = json.load(response)
            durations.append((perf_counter() - started) * 1000)
            if body["status"] != expected:
                raise RuntimeError(f"{name}: expected {expected}, received {body['status']}")
        results.append({
            "fixture": name, "runs": args.runs, "status": expected,
            "median_http_ms": round(statistics.median(durations), 3),
            "max_http_ms": round(max(durations), 3),
            "under_10_seconds": max(durations) < 10000,
        })
    print(json.dumps(results, indent=2))
    return 0 if all(result["under_10_seconds"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
