import hashlib
import json

import pytest

from scripts.a03_evidence_analysis import audit_repeat, coverage_edits


def test_coverage_ablation_detects_existing_question_changes():
    baseline = [{"id": "a", "question": "original question", "must_abstain": False}]
    added = [{"id": str(i), "question": f"new question {i}", "must_abstain": False,
              "author_type": "synthetic"} for i in range(6)]
    assert coverage_edits(baseline, added) == (added, ["a"])
    with pytest.raises(ValueError, match="existing coverage"):
        coverage_edits(baseline, [{**baseline[0], "question": "new wording"}, *added])


def test_trace_audit_rejects_prompt_hash_mismatch():
    messages = [{"role": "user", "content": "test"}]
    response = {"trace_id": "t"}
    report = {"samples": {"clean": [{"query": "test", "response": response}]},
              "index_fingerprint": "pin", "seed": 3083}
    attempt = {"messages": messages, "parameters": {"options": {"seed": 3083}},
               "sha256": hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()}
    events = {"t": {"trace_id": "t", "timestamp": "2026-11-28T04:00:00+05:00",
                    "response": response, "query": "test", "index_fingerprint": "pin",
                    "prompt_attempts": [attempt], "cache": "skip"}}
    result = audit_repeat(report, events)
    assert result["queries"] == result["verified_prompt_attempts"] == 1
    assert result["cache_outcomes"] == {"skip": 1}
    attempt["sha256"] = "invalid"
    with pytest.raises(ValueError, match="prompt digest"):
        audit_repeat(report, events)

