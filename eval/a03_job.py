"""Run or replay A03 evidence inside the Kubernetes evaluation Job."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from .a03 import compare, decide, evaluate, fingerprint, read, utc, write


def required_env(key: str) -> str:
    return os.environ[key]


def reviewed(path: Path) -> dict:
    report = read(path)
    if report.get("status") != "COMPLETE" or not report.get("review_sha256"):
        raise ValueError(f"reviewed model evidence required: {path.name}")
    source = path.with_name(path.name.replace("-reviewed.json", ".json"))
    if report.get("reviewed_report_sha256") != fingerprint(source):
        raise ValueError(f"review no longer matches the collected run: {path.name}")
    original = read(source)
    assessed = {**original, "generation": {**original["generation"],
                                           "faithfulness": report["generation"]["faithfulness"],
                                           "human_labels": report["generation"]["human_labels"]},
                "status": "COMPLETE", "review_sha256": report["review_sha256"],
                "reviewed_report_sha256": report["reviewed_report_sha256"]}
    if assessed != report or report["generation"]["human_labels"] < 8:
        raise ValueError(f"the review changes measured fields: {path.name}")
    return report


def main() -> int:
    root = Path("/results")
    run_name = required_env("JOB_RUN")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", run_name):
        raise ValueError("unsafe Kubernetes run name")
    directory = root / run_name
    directory.mkdir(exist_ok=False)
    replay = os.getenv("REPLAY_RUN", "")
    action = os.getenv("EVAL_ACTION", "collect")
    try:
        if action == "collect":
            measured = {}
            for name, service, key in (("baseline", "LIVE_API", "BASELINE_K"),
                                       ("candidate", "CANDIDATE_API", "CANDIDATE_K")):
                reports = []
                for run in (1, 2):
                    args = argparse.Namespace(
                        api=required_env(service), top_k=int(required_env(key)), seed=3083,
                        golden=Path(os.getenv("A03_GOLDEN", "/data/golden.jsonl")),
                        pairs=Path("/data/embedding-pairs.json"), traces=Path("/traces"),
                        embed_model=required_env("EMBED_MODEL"), llm=required_env("LLM_MODEL"),
                        ollama=required_env("OLLAMA_URL"), human_labels=None)
                    file = directory / f"{name}-{run}.json"
                    report = evaluate(args, file)
                    print(json.dumps({"file": str(file), "status": report["status"],
                                      "retrieval": report.get("retrieval"),
                                      "generation": report.get("generation"),
                                      "error": report.get("error")}), flush=True)
                    reports.append(report)
                write(directory / f"{name}-repeat.json", compare(*reports))
                measured[name] = reports[0]
            decision = decide(measured["baseline"], measured["candidate"],
                              read(Path("/policy/policy.json")))
        elif action == "gate" and re.fullmatch(r"[a-z0-9][a-z0-9.-]*", replay):
            decisions = [
                decide(reviewed(root / replay / f"baseline-{i}-reviewed.json"),
                       reviewed(root / replay / f"candidate-{i}-reviewed.json"),
                       read(Path("/policy/policy.json")))
                for i in (1, 2)]
            decision = {**decisions[0], "passed": all(item["passed"] for item in decisions),
                        "repeats": decisions, "reviewed_run": replay}
        else:
            raise ValueError("use EVAL_ACTION=collect or gate with a safe REPLAY_RUN")
    except (ValueError, OSError, TypeError, KeyError) as exc:
        decision = {"timestamp": utc(), "passed": False, "errors": [str(exc)]}
    decision["policy_sha256"] = fingerprint(Path("/policy/policy.json"))
    write(directory / "gate.json", decision)
    print(json.dumps(decision, ensure_ascii=True), flush=True)
    return int(not decision["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
