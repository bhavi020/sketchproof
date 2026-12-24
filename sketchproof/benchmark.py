"""Measure the rule-based repair against three original layout fixtures."""
import json
from time import perf_counter

from .repair import run_repair
from .samples import SAMPLES, initial_draft


def benchmark():
    cases = []
    for name, blueprint in SAMPLES.items():
        started = perf_counter()
        draft = initial_draft(blueprint,sample=True)
        result = run_repair(blueprint,draft,"local")
        cases.append({
            "sample": name,
            "checks": len(result["report"]["checks"]),
            "before_failed": result["before_failed"],
            "after_failed": result["report"]["failed"],
            "accepted": result["accepted"],
            "total_ms": round((perf_counter()-started)*1000),
        })
    return {
        "method":"Chromium measurements with a known-defect baseline and rule-based repair",
        "cases":cases,
        "note":"Original fixtures with injected defects. Results do not measure live AI quality or user-sketch accuracy.",
    }


if __name__ == "__main__":
    print(json.dumps(benchmark(),indent=2))

