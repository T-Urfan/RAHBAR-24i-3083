"""Analyze the effect of the six coverage labels and audit the real baseline traces."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from eval.a03 import coverage, fingerprint, read, trace_rows, trace_summary, utc, write
from eval.run_eval import load_golden


def coverage_edits(original: list[dict], revised: list[dict]) -> tuple[list[dict], list[str]]:
    left = {row["id"]: row for row in original}
    right = {row["id"]: row for row in revised}
    if any((left[key]["question"], left[key]["must_abstain"]) !=
           (right[key]["question"], right[key]["must_abstain"]) for key in left.keys() & right):
        raise ValueError("existing coverage questions or abstention flags changed")
    added = [row for row in revised if row["id"] not in left]
    if len(added) != 6 or any(row.get("author_type") != "synthetic" for row in added):
        raise ValueError("expected six synthetic additions with explicit provenance")
    return added, sorted(left.keys() - right.keys())


def audit_repeat(report: dict, events: dict[str, dict]) -> dict:
    rows = [events[sample["response"]["trace_id"]] for sample in report["samples"]["clean"]]
    if not rows or len({row["trace_id"] for row in rows}) != len(rows):
        raise ValueError("missing or duplicate clean trace")
    for row, sample in zip(rows, report["samples"]["clean"], strict=True):
        if row["response"] != sample["response"] or row["query"] != sample["query"]:
            raise ValueError(f"trace response or query mismatch for {row['trace_id']}")
        if row["index_fingerprint"] != report["index_fingerprint"]:
            raise ValueError(f"index fingerprint mismatch for {row['trace_id']}")
        for attempt in row["prompt_attempts"]:
            messages = json.dumps(attempt["messages"], ensure_ascii=False, sort_keys=True)
            if hashlib.sha256(messages.encode()).hexdigest() != attempt["sha256"]:
                raise ValueError(f"prompt digest mismatch for {row['trace_id']}")
            if attempt["parameters"]["options"]["seed"] != report["seed"]:
                raise ValueError(f"generation seed mismatch for {row['trace_id']}")
    times = [datetime.fromisoformat(row["timestamp"]) for row in rows]
    metrics = trace_summary(rows, min(times).isoformat(),
                            (max(times) + timedelta(microseconds=1)).isoformat())
    return {**metrics, "trace_ids": [row["trace_id"] for row in rows],
            "verified_prompt_attempts": sum(len(row["prompt_attempts"]) for row in rows),
            "cache_outcomes": dict(Counter(row["cache"] for row in rows))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    original = Path("eval/golden.jsonl")
    revised = Path("eval/a03-data/golden-updated.jsonl")
    queries = Path("eval/a03-data/queries.json")
    prior = read(Path("eval/results/a03-windows-verified/coverage-closure.json"))
    if (fingerprint(queries), fingerprint(original), fingerprint(revised)) != (
            prior["sample_sha256"], prior["before"]["golden_sha256"],
            prior["after"]["golden_sha256"]):
        raise ValueError("coverage inputs differ from the preserved run")
    base = load_golden(original)
    added, removed = coverage_edits(base, load_golden(revised))
    if removed != ["a3-poster"]:
        raise ValueError("expected the separately withdrawn poster policy")
    additions_only = args.out / "golden-additions-only.jsonl"
    additions_only.write_text("".join(json.dumps(row) + "\n" for row in base + added),
                              encoding="utf-8")
    experiment = coverage(queries, original, additions_only, prior["threshold"])
    if experiment["before"] != prior["before"]:
        raise ValueError("coverage scorer no longer reproduces the preserved baseline")
    gold_ids = {row["id"] for row in added}
    remaining = {
        "added": [item for item in added],
        "removed_in_published_batch": removed,
        "evaluated_queries": len(experiment["after"]["rows"]),
        "sample_sha256": prior["sample_sha256"], "threshold": prior["threshold"],
        "minimum_coverage": prior["minimum_coverage"],
        "original": prior["before"]["coverage_rate"],
        "additions_only": experiment["after"],
        "batch_b_withdrawal_and_additions": prior["after"]["coverage_rate"],
        "batch_b_gaps_by_topic": prior["after"]["uncovered_by_topic"],
        "closed_by_added_labels": [
            row for old, row in zip(prior["before"]["rows"], experiment["after"]["rows"], strict=True)
            if not old["covered"] and row["covered"] and row["closest_id"] in gold_ids
        ],
    }
    write(args.out / "coverage-ablation.json", remaining)
    traces = trace_rows(Path("traces/a03-ollama-isolated-dual"))
    by_id = {row["trace_id"]: row for row in traces}
    if len(by_id) != len(traces):
        raise ValueError("duplicate trace ID in preserved source")
    in_dir = Path("eval/results/a03-ollama-isolated/evaluation-dual")
    write(args.out / "model-trace-audit.json", {
        "timestamp": utc(), "cache_enabled": False,
        "repeats": {
            str(i): audit_repeat(read(in_dir / f"k5-repeat-{i}.json"), by_id)
            for i in (1, 2)
        },
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

