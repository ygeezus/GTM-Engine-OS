#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncAzureOpenAI

csv.field_size_limit(sys.maxsize)

load_dotenv()

DEFAULT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4o")
DEFAULT_API_VERSION = os.environ.get(
    "OPENAI_API_VERSION",
    os.environ.get("AZURE_OPENAI_API_VERSION", "2025-01-01-preview"),
)

SCHEMA = {
    "type": "object",
    "properties": {
        "row_id": {"type": "string"},
        "cleaned_job_title": {"type": "string"},
    },
    "required": ["row_id", "cleaned_job_title"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You will be given a job title that may contain additional information or qualifiers.

Rewrite it the way a person would say it out loud in a message: short, natural, and
still specific enough to identify what the person actually does.

The result gets dropped into a sentence like "Saw you're <title> at <company>", so it
must read like normal speech, not like a database field.

Examples:
- Sales Representative -> Sales Rep
- Chief Marketing Officer -> CMO
- Chief Executive Officer -> CEO
- Director of Creative Marketing -> Creative Director
- Director of Brand Marketing -> Brand Marketing Director
- Senior Director Global Marketing -> Marketing Director
- Director of Design Systems -> Design Director
- VP, Associate Creative Director -> Creative Director
- Senior Creative Director, New Business & Brand Partnerships -> Creative Director
- Marketing Director of Provider Programs & Customer Engagement -> Marketing Director
- Head of Ecommerce & Digital Trading -> Head of Ecommerce
- Owner / Founder / Creative Lead -> Founder

Rules:
1. ALWAYS keep the functional word that says what the person does -- creative, brand,
   design, marketing, ecommerce, content, growth, product. NEVER reduce a title to a
   bare "Director", "Manager", "VP", "Head" or "Lead"; that strips the meaning and is
   worse than the original.
2. Drop scope, region, business-unit, parentheticals, and lists of extra duties.
3. Drop "Senior"/"Global"/"Associate"-style padding unless removing it changes the role.
4. Aim for 2-3 words. Never exceed 4.
5. Preserve widely-used abbreviations (CEO, CMO, COO, CFO, CCO, VP) as-is.
6. If the input is empty or is not a job title, return an empty string.
7. Return strict JSON only."""


@dataclass
class RowTask:
    row_id: str
    row_index: int
    title: str


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Clean job titles from a CSV using Azure OpenAI.")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--title-column", required=True)
    p.add_argument("--row-id-column", default="")
    p.add_argument("--output-column", default="job_title_cleaned")
    p.add_argument("--deployment", default=DEFAULT_DEPLOYMENT)
    p.add_argument("--api-version", default=DEFAULT_API_VERSION)
    p.add_argument("--concurrency", type=int, default=40)
    p.add_argument("--max-retries", type=int, default=3)
    p.add_argument("--timeout", type=int, default=60)
    p.add_argument("--sample", type=int, default=0)
    p.add_argument("--cache-path", default="")
    return p.parse_args()


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is not set")
    return value


def _clean_text(value: str | None) -> str:
    return (value or "").strip()


def _make_row_id(row: dict[str, str], row_index: int, row_id_column: str) -> str:
    if row_id_column:
        value = _clean_text(row.get(row_id_column))
        if value:
            return value
    raw = json.dumps(row, sort_keys=True, ensure_ascii=False)
    return f"row-{row_index + 1}-{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:12]}"


def load_rows(args: argparse.Namespace) -> tuple[list[dict[str, str]], list[str]]:
    with Path(args.input).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or [])
    if args.title_column not in fieldnames:
        raise RuntimeError(f"Column not found: {args.title_column}")
    if args.row_id_column and args.row_id_column not in fieldnames:
        raise RuntimeError(f"Column not found: {args.row_id_column}")
    if args.sample > 0:
        rows = rows[: args.sample]
    return rows, fieldnames


def build_tasks(rows: list[dict[str, str]], args: argparse.Namespace) -> list[RowTask]:
    return [
        RowTask(
            row_id=_make_row_id(row, i, args.row_id_column),
            row_index=i,
            title=_clean_text(row.get(args.title_column)),
        )
        for i, row in enumerate(rows)
    ]


def _cache_key(task: RowTask) -> str:
    return hashlib.sha1(task.title.encode("utf-8")).hexdigest()


def load_cache(path: Path) -> dict[str, dict]:
    cache: dict[str, dict] = {}
    if not path.exists():
        return cache
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            key = obj.get("cache_key")
            if key:
                cache[key] = obj
    return cache


def append_cache(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")


def _messages(task: RowTask) -> list[dict[str, str]]:
    user = "\n".join([f"row_id: {task.row_id}", f"job_title: {task.title or 'N/A'}"])
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def _is_reasoning_model(deployment: str) -> bool:
    return deployment.lower().startswith("gpt-5")


async def _chat_json(client: AsyncAzureOpenAI, args: argparse.Namespace, task: RowTask) -> dict:
    last_error = None
    token_kwargs = (
        {"max_completion_tokens": 120, "temperature": 1}
        if _is_reasoning_model(args.deployment)
        else {"max_tokens": 120, "temperature": 0}
    )
    for attempt in range(args.max_retries):
        try:
            response = await client.chat.completions.create(
                model=args.deployment,
                messages=_messages(task),
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "job_title_cleaner",
                        "strict": True,
                        "schema": SCHEMA,
                    },
                },
                timeout=args.timeout,
                **token_kwargs,
            )
            content = response.choices[0].message.content
            if not content:
                raise RuntimeError("empty response")
            return json.loads(content)
        except Exception as e:
            last_error = e
            if attempt < args.max_retries - 1:
                await asyncio.sleep(min(2 ** attempt, 5))
    raise RuntimeError(str(last_error) if last_error else "request failed")


async def process(rows: list[dict[str, str]], tasks: list[RowTask], args: argparse.Namespace) -> tuple[list[dict[str, str]], dict]:
    client = AsyncAzureOpenAI(
        api_key=_require_env("AZURE_OPENAI_API_KEY"),
        api_version=args.api_version,
        azure_endpoint=_require_env("AZURE_OPENAI_ENDPOINT"),
    )
    cache_path = Path(args.cache_path) if args.cache_path else Path(args.output).with_suffix(".cache.jsonl")
    cache = load_cache(cache_path)
    sem = asyncio.Semaphore(max(1, args.concurrency))
    results: dict[int, dict] = {}
    stats = {"rows_total": len(rows), "rows_completed": 0, "rows_failed": 0, "cache_hits": 0}

    async def _one(task: RowTask) -> None:
        cache_key = _cache_key(task)
        cached = cache.get(cache_key)
        if cached:
            results[task.row_index] = cached["result"]
            stats["rows_completed"] += 1
            stats["cache_hits"] += 1
            return
        async with sem:
            try:
                payload = await _chat_json(client, args, task)
                result = {
                    "row_id": payload["row_id"],
                    args.output_column: _clean_text(payload["cleaned_job_title"]),
                }
                results[task.row_index] = result
                append_cache(cache_path, {"cache_key": cache_key, "result": result})
                stats["rows_completed"] += 1
            except Exception as e:
                results[task.row_index] = {"__error__": str(e)}
                stats["rows_failed"] += 1

    await asyncio.gather(*[_one(task) for task in tasks])

    output_rows = []
    for i, row in enumerate(rows):
        merged = dict(row)
        result = results.get(i, {})
        merged[args.output_column] = result.get(args.output_column, "")
        if "__error__" in result:
            merged["cleaning_error"] = result["__error__"]
        output_rows.append(merged)
    return output_rows, stats


def write_output(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


async def main() -> None:
    args = parse_args()
    rows, fieldnames = load_rows(args)
    tasks = build_tasks(rows, args)
    output_rows, stats = await process(rows, tasks, args)
    output_fields = list(fieldnames)
    if args.output_column not in output_fields:
        output_fields.append(args.output_column)
    if "cleaning_error" not in output_fields:
        output_fields.append("cleaning_error")
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_output(out, output_rows, output_fields)
    out.with_suffix(".summary.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(f"[done] wrote {out}")


if __name__ == "__main__":
    asyncio.run(main())
