from __future__ import annotations

import hashlib
from copy import deepcopy
from pathlib import Path

from eval.a03 import METRICS, _manual, coverage, decide, trace_summary, write
from eval.a03_data import generate
from eval.run_eval import load_golden

POLICY = Path(__file__).resolve().parents[1] / "k8s/overlays/a03/policy.json"


def reports() -> tuple[dict, dict, dict]:
    from eval.a03 import read

    report = {"mode": "ollama", "status": "COMPLETE", "configuration": {"top_k": 5},
              "seed": 3083, "golden_sha256": "a" * 64, "pairs_sha256": "b" * 64,
              "index_fingerprint": "c" * 64, "models": {"model": "d" * 64},
              'shared_settings': {'cache_enabled': False}, 'golden_audit': {'passed': True}}
    for metric in METRICS:
        category, field = metric.split(".", 1)
        report.setdefault(category, {})[field] = .96
    report["embedding"]["max_repeat_delta"] = 0
    report["robustness"]["recall@5_drop"] = .05
    candidate = deepcopy(report)
    candidate["configuration"]["top_k"] = 6
    return report, candidate, read(POLICY)


def test_release_uses_every_metric_and_accepts_only_a_comparable_candidate() -> None:
    base, candidate, policy = reports()
    gate = decide(base, candidate, policy)
    assert gate["passed"]
    assert {item["metric"] for item in gate["checks"]} == METRICS
    candidate["shared_settings"]["cache_enabled"] = True
    assert not decide(base, candidate, policy)["passed"]


def test_gate_rejects_regression_missing_metric_and_nonfinite_numbers() -> None:
    base, candidate, policy = reports()
    candidate["retrieval"]["recall@5"] = .83
    assert not decide(base, candidate, policy)["passed"]
    candidate["retrieval"]["recall@5"] = .96
    for value in (None, True, "0.96", float("nan"), float("inf"), 2):
        candidate["generation"]["faithfulness"] = value
        assert not decide(base, candidate, policy)["passed"]
    del base["embedding"]["gap"]
    assert not decide(base, candidate, policy)["passed"]


def test_gate_blocks_partial_lexical_and_blank_rules() -> None:
    base, candidate, policy = reports()
    for key, value in (("status", "PARTIAL"), ("mode", "lexical")):
        invalid = {**candidate, key: value}
        assert not decide(base, invalid, policy)["passed"]
    policy["metrics"]["embedding.gap"] = {}
    assert not decide(base, candidate, policy)["passed"]


def test_review_is_bound_to_text_and_citations(tmp_path: Path) -> None:
    label_path = tmp_path / "labels.json"
    citations = [{"source": "source.md", "page": 1}]
    rows = [{"id": str(i), "response": {"answer": f"response {i}", "citations": citations,
                                        "answered_from_context": True}} for i in range(8)]
    labels = [{"id": row["id"], "citations": citations, "faithful": True, "reviewer": "test",
               "rationale": "test fixture",
               "answer_sha256": hashlib.sha256(row["response"]["answer"].encode()).hexdigest()}
              for row in rows]
    write(label_path, labels)
    assert _manual(label_path, rows) == (1.0, 8)
    rows[0]["response"]["answer"] = "different"
    import pytest
    with pytest.raises(ValueError, match="mismatched"):
        _manual(label_path, rows)


def test_reproducible_fixtures_and_gap_closure(tmp_path: Path) -> None:
    generate(tmp_path)
    golden = tmp_path / "golden.jsonl"
    rows = load_golden(golden)
    assert len(rows) == 25
    assert sum(not row["must_abstain"] for row in rows) == 20
    assert all(row["relevant"][0]["page"] == 1 for row in rows if not row["must_abstain"])
    metrics = coverage(tmp_path / "queries.json", golden, tmp_path / "golden-updated.jsonl", .4)
    assert metrics['before']['coverage_rate'] < .85
    assert metrics["after"]["coverage_rate"] >= .85
    assert metrics["after"]["below_threshold"] > 0
    assert metrics["before"]["uncovered_by_topic"]["compost"]


def test_trace_stats_use_half_open_window() -> None:
    event = {"timestamp": "2026-11-28T01:00:00+05:00", "retrieved": [{"score": .77}],
             "latency_ms": {"retrieve": 9}, "cache": "hit", "abstention": None,
             "injection": [{"chunk_id": "test"}]}
    excluded = {**event, "timestamp": "2026-11-28T02:00:00+05:00"}
    output = trace_summary([event, excluded], "2026-11-28T01:00:00+05:00",
                           "2026-11-28T02:00:00+05:00")
    assert output["queries"] == 1
    assert output["cache_hit_rate"] == 1.0
    assert output["top1_score_distribution"] == {"0.6_to_0.8": 1}
    assert output["injected_passages"] == 1
    assert output["p95_ms"]["retrieve"] == 9
