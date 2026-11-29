"""Print compact, source-linked A03 evidence for terminal appendix captures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INGEST = ROOT / "eval/results/master-a03-ingest-20261128-035104/lake/reports"
RUNS = ROOT / "eval/results/a03-cluster-evaluation-20261128-192957"
REVIEWED = RUNS / "reviewed-eval-rerun"
ANALYSIS = ROOT / "eval/results/a03-final-analysis-20261128-041441"


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verification() -> None:
    reports = sorted(INGEST.glob("*.json"))
    batch = next(read(path) for path in reports if len(read(path)["documents"]) == 23
                 and sum(read(path)["embedded_chunks"].values()) == 8)
    print("A1 | Batch B verification | Q=quality C=completeness R=recency E=exact S=semantic")
    for row in batch["documents"]:
        checks = row["checks"]
        flags = " ".join(f"{short}:{checks[key]}" for short, key in
                         (("Q", "quality"), ("C", "completeness"), ("R", "recency"),
                          ("E", "exact"), ("S", "semantic")))
        reason = "; ".join(row.get("reasons") or [])
        print(f"{row['document_id']:<18} {flags} {reason}".rstrip())


def unchanged() -> None:
    report = next(read(path) for path in sorted(INGEST.glob("*.json"))
                  if read(path)["status"] == "UNCHANGED")
    print("A2 | unchanged corpus rerun")
    print("status:", report["status"], "documents:", len(report["documents"]))
    print("embedded chunks by document:", report["embedded_chunks"])
    print("total embedded chunks:", sum(report["embedded_chunks"].values()))


def evaluation() -> None:
    print("B | all three test levels, corrected golden set, same golden SHA-256")
    for name in ("baseline-1", "baseline-2", "candidate-1", "candidate-2"):
        report = read(REVIEWED / f"{name}-human-reviewed.json")
        print(name, "top_k", report["configuration"]["top_k"],
              "golden", report["golden_sha256"][:16])
        print("  module: embedding gap", round(report["embedding"]["gap"], 4),
              "repeat delta", report["embedding"]["max_repeat_delta"])
        print("  component: recall@5", report["retrieval"]["recall@5"],
              "MRR", report["retrieval"]["MRR"],
              "nDCG@5", report["retrieval"]["nDCG@5"])
        print("  end-to-end: citation", report["generation"]["citation_validity"],
              "abstention", report["generation"]["abstention_correctness"],
              "faithfulness", report["generation"]["faithfulness"],
              "human labels", report["generation"]["human_labels"])


def gate() -> None:
    print("C | release policy from k8s/overlays/a03/policy.json")
    for label, path in (("initial missing-review gate", REVIEWED / "gate.json"),
                        ("confirmed repeat 1", REVIEWED / "gate-human-reviewed-1.json"),
                        ("confirmed repeat 2", REVIEWED / "gate-human-reviewed-2.json")):
        report = read(path)
        failed = [row["metric"] for row in report["checks"] if not row["passed"]]
        print(label, "PASS" if report["passed"] else "FAIL",
              "failed metrics", failed, "errors", report["errors"])
    cluster = read(REVIEWED / "kubernetes-gate-human-reviewed.json")
    print("Kubernetes Job: a03-final-gate-20261129",
          "PASS" if cluster["passed"] else "FAIL",
          "repeats", [item["passed"] for item in cluster["repeats"]],
          "reviewed run", cluster["reviewed_run"])


def coverage() -> None:
    report = read(ANALYSIS / "coverage-ablation.json")
    print("E | 40 queries, lexical cosine threshold 0.40")
    for key in ("original", "additions_only", "batch_b_withdrawal_and_additions"):
        value = report[key]
        rate = value["coverage_rate"] if isinstance(value, dict) else value
        print(key, "coverage", f"{rate:.1%}",
              "covered", round(rate * report["evaluated_queries"]),
              "questions", report["evaluated_queries"])


def rollback() -> None:
    response = read(RUNS / "rollback-response.json")
    trace = read(RUNS / "rollback-trace-summary.json")
    print("F | saved controlled rollback result")
    print("answer after undo:", response.get("answer"))
    print("trace ID:", response.get("trace_id"))
    print("collection:", trace.get("collection"))
    print("embedding model:", trace.get("embed_model"))
    print("embedding digest:", trace.get("embed_digest"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("section", choices=("verification", "unchanged", "evaluation",
                                             "gate", "coverage", "rollback"))
    args = parser.parse_args()
    globals()[args.section]()


if __name__ == "__main__":
    main()
