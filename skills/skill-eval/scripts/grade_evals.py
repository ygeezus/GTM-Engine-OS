#!/usr/bin/env python3
"""
Grade eval assertions against actual skill output using Azure OpenAI.

Usage:
  python grade_evals.py --output path/to/output.md --assertions '["assertion 1", "assertion 2"]'
  python grade_evals.py --output path/to/output.md --assertions '["..."]' --write path/to/grading.json
"""
import argparse
import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(REPO_ROOT / ".env")

SYSTEM_PROMPT = """You are an eval grader for GTM automation skills. For each assertion, determine whether the actual output PASSES or FAILS.

Rules:
- PASS only when there is clear, concrete evidence in the output.
- FAIL when the assertion is not fully met — partial credit = FAIL.
- Evidence must directly quote or cite the output. Do not give benefit of the doubt.
- Do not assume intent; judge what is actually present in the output.

Return JSON only:
{"results": [{"assertion": "...", "passed": true, "evidence": "..."}, ...]}"""


def grade(output_text: str, assertions: list[str]) -> dict:
    api_key = os.environ["AZURE_OPENAI_API_KEY"]
    endpoint = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
    deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
    api_version = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

    url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
    headers = {"api-key": api_key, "Content-Type": "application/json"}

    user_content = f"""Actual output to grade:
---
{output_text}
---

Assertions to evaluate (return one result per assertion, in order):
{json.dumps(assertions, indent=2)}"""

    payload = {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "max_tokens": 2000,
    }

    r = httpx.post(url, headers=headers, json=payload, timeout=30)
    r.raise_for_status()

    content = json.loads(r.json()["choices"][0]["message"]["content"])
    results = content.get("results", [])

    passed = sum(1 for r in results if r.get("passed"))
    total = len(results)

    return {
        "assertion_results": results,
        "summary": {
            "passed": passed,
            "failed": total - passed,
            "total": total,
            "pass_rate": round(passed / total, 2) if total else 0,
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output.md file")
    parser.add_argument(
        "--assertions", required=True, help="JSON array of assertion strings"
    )
    parser.add_argument("--write", help="Path to write grading.json (optional)")
    args = parser.parse_args()

    output_path = Path(args.output)
    if not output_path.exists():
        print(f"ERROR: {output_path} does not exist", file=sys.stderr)
        sys.exit(1)

    output_text = output_path.read_text()
    assertions = json.loads(args.assertions)

    result = grade(output_text, assertions)

    if args.write:
        write_path = Path(args.write)
        write_path.parent.mkdir(parents=True, exist_ok=True)
        write_path.write_text(json.dumps(result, indent=2))
        print(f"Grading written to {write_path}")

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
