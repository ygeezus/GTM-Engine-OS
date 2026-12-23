#!/usr/bin/env python3
"""
Aggregate grading.json files across an iteration into benchmark.json.

Usage:
  python aggregate_benchmark.py --iteration-dir evals/spam-guard/iteration-1/
"""
import argparse
import json
import statistics
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--iteration-dir",
        required=True,
        help="Path to the iteration directory (e.g. evals/spam-guard/iteration-1/)",
    )
    args = parser.parse_args()

    iteration_dir = Path(args.iteration_dir)
    configs = {"with_skill": [], "without_skill": []}

    for eval_dir in sorted(d for d in iteration_dir.iterdir() if d.is_dir()):
        for config in configs:
            grading_file = eval_dir / config / "grading.json"
            timing_file = eval_dir / config / "timing.json"
            if not grading_file.exists():
                continue
            grading = json.loads(grading_file.read_text())
            timing = json.loads(timing_file.read_text()) if timing_file.exists() else {}
            configs[config].append(
                {
                    "eval": eval_dir.name,
                    "pass_rate": grading["summary"]["pass_rate"],
                    "passed": grading["summary"]["passed"],
                    "total": grading["summary"]["total"],
                    "tokens": timing.get("total_tokens"),
                    "duration_ms": timing.get("duration_ms"),
                }
            )

    result = {"run_summary": {}}

    for config, runs in configs.items():
        if not runs:
            continue
        pass_rates = [r["pass_rate"] for r in runs]
        tokens = [r["tokens"] for r in runs if r["tokens"]]
        durations = [r["duration_ms"] for r in runs if r["duration_ms"]]

        result["run_summary"][config] = {
            "pass_rate": {
                "mean": round(statistics.mean(pass_rates), 2),
                "stddev": round(statistics.stdev(pass_rates), 2)
                if len(pass_rates) > 1
                else 0,
            },
            "tokens": {
                "mean": round(statistics.mean(tokens)) if tokens else None
            },
            "time_seconds": {
                "mean": round(statistics.mean(durations) / 1000, 1) if durations else None
            },
            "per_eval": runs,
        }

    if (
        "with_skill" in result["run_summary"]
        and "without_skill" in result["run_summary"]
    ):
        ws = result["run_summary"]["with_skill"]["pass_rate"]["mean"]
        wo = result["run_summary"]["without_skill"]["pass_rate"]["mean"]
        result["run_summary"]["delta"] = {"pass_rate": round(ws - wo, 2)}

    benchmark_path = iteration_dir / "benchmark.json"
    benchmark_path.write_text(json.dumps(result, indent=2))

    print(f"Benchmark written to {benchmark_path}")
    print()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
