"""Local CPU and memory measurements. Keep timing out of deterministic replay."""

import argparse
from collections import defaultdict
import json
import platform
import resource
from statistics import median
import subprocess
from time import perf_counter

from solid.campaign import cases, run_case
from solid.bundle import encode, publish, digest
from solid.intent import Fault


def sample(count):
    cohort = cases()
    outcomes = defaultdict(list)
    digests = []
    for _ in range(count):
        rows = []
        for item in cohort:
            start = perf_counter()
            result = run_case(item)
            outcomes[result.get("family", "rejected")].append((perf_counter() - start) * 1000)
            rows.append(result)
        digests.append(digest(encode(rows)))
    if len(set(digests)) != 1:
        raise Fault("benchmark", "The campaign changed between runs.")
    memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "machine": platform.machine(),
        "system": platform.system(),
        "python": platform.python_version(),
        "repetitions": count,
        "requests": len(cohort),
        "result_sha256": digests[0],
        "peak_rss_bytes": memory if platform.system() == "Darwin" else memory * 1024,
        "timings_ms": {
            key: {
                "median": round(median(values), 4),
                "max": round(max(values), 4),
                "raw": list(map(lambda v: round(v, 4), values)),
            }
            for key, values in outcomes.items()
        },
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--runs", type=int, choices=range(1, 6), default=3)
    cli.add_argument("--out", required=True)
    args = cli.parse_args()
    data = sample(args.runs)
    publish(args.out, encode(data))
    print(json.dumps({k: v for k, v in data.items() if k != "timings_ms"}))
