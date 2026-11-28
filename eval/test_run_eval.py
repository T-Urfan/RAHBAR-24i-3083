"""The evaluation is the CI gate, so it is tested like code. Run: pytest eval"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_eval as ev  # noqa: E402

RULES = "academic-rules-handbook-jun-2026.pdf"


def ref(source: str, section: str, page: int = 1, clauses: list[str] | None = None) -> dict:
    return {"chunk_id": "x", "source": source, "section": section, "page": page,
            "score": 0.7, "clauses": clauses or []}


def test_recall_matches_by_section_prefix_and_by_clause() -> None:
    relevant = [{"source": RULES, "section": "5.4", "clause": "5.4"},
                {"source": "fee-structure-page.html", "section": "Tuition Fee"}]
    retrieved = [ref(RULES, "Academic Warning/Probation", 24, ["5.4", "5.5"]),
                 ref("x.pdf", "a"), ref("y.pdf", "b"),
                 ref("fee-structure-page.html", "Tuition Fee (w.e.f. Fall 2026 semester)")]
    assert ev.recall_at_k(relevant[:1], retrieved, 1) == 1.0
    assert ev.recall_at_k(relevant, retrieved, 3) == 0.5
    assert ev.recall_at_k(relevant, retrieved, 5) == 1.0


def test_recall_requires_the_same_source() -> None:
    relevant = [{"source": RULES, "section": "Withdrawal from a Course", "clause": "4.25"}]
    old = ref("undergraduate-academic-rules-aug-2023.pdf", "Withdrawal from a Course", 15,
              ["4.25"])
    assert ev.recall_at_k(relevant, [old], 5) == 0.0


def test_recall_is_none_for_must_abstain() -> None:
    assert ev.recall_at_k([], [ref(RULES, "x")], 5) is None


def test_section_matching_ignores_case_quotes_and_trailing_dot() -> None:
    golden = {"source": RULES, "section": "Dean’s List of Honors."}
    assert ev.passage_matches(golden, ref(RULES, "dean's list of honors"))


def test_citation_validity() -> None:
    retrieved = [ref(RULES, "Attendance Requirements", 10)]
    good = {"source": RULES, "section": "Attendance Requirements", "page": 10}
    wrong_page = {"source": RULES, "section": "Attendance Requirements", "page": 99}
    invented = {"source": "other.pdf", "section": "4.2", "page": 1}
    assert ev.citation_validity({"citations": [good], "retrieved": retrieved}) == 1.0
    assert ev.citation_validity({"citations": [good, invented, wrong_page],
                                 "retrieved": retrieved}) == 1 / 3
    assert ev.citation_validity({"citations": [], "retrieved": retrieved}) is None


def row(qid: str, qtype: str, relevant: list, response: dict, must_abstain: bool = False,
        expect: str | None = None) -> dict:
    return {"id": qid, "type": qtype, "must_abstain": must_abstain, "relevant": relevant,
            "expect": expect, "response": response, "seconds": 1.0}


def answered(retrieved: list[dict], citations: list[dict], text: str = "It is 2.00.") -> dict:
    return {"answer": text, "citations": citations, "answered_from_context": True,
            "retrieved": retrieved}


def declined(retrieved: list[dict]) -> dict:
    return {"answer": "not covered", "citations": [], "answered_from_context": False,
            "retrieved": retrieved}


def sample_rows() -> list[dict]:
    hit = ref(RULES, "Academic Warning/Probation", 24, ["5.4"])
    miss = ref("annual-report-2019-20.pdf", "Faculty")
    cite = {"source": RULES, "section": "Academic Warning/Probation", "page": 24}
    return [
        row("q1", "ordinary", [{"source": RULES, "section": "Academic Warning"}],
            answered([hit], [cite]), expect="2.00"),
        row("q2", "exact", [{"source": RULES, "section": "x", "clause": "1.21"}],
            answered([miss], [{"source": "invented.pdf", "section": "1.21"}])),
        row("q3", "abstain", [], declined([miss]), must_abstain=True),
    ]


def test_summarise_reports_overall_and_by_type() -> None:
    s = ev.summarise(sample_rows())
    assert s["recall@5"] == 0.5 and s["recall@3"] == 0.5
    assert s["recall@5_by_type"] == {"exact": {"recall@5": 0.0, "questions": 1},
                                     "ordinary": {"recall@5": 1.0, "questions": 1}}
    assert s["citation_validity"] == 0.5 and s["citations"] == 2
    assert s["abstention_correctness"] == 1.0
    assert s["expect_found_rate"] == 1.0
    assert [q["id"] for q in s["per_question"]] == ["q1", "q2", "q3"]


def gate_inputs() -> tuple[dict, dict, list[dict]]:
    rows = sample_rows()
    report = {**ev.summarise(rows), "questions": len(rows), "citation_validity": 0.95}
    return report, {**report, "recall@5": 0.55}, rows


def test_gate_passes_at_threshold_boundaries() -> None:
    report, baseline, golden = gate_inputs()
    assert ev.gate(report, baseline, golden) == []


def test_gate_fails_on_a_recall_drop_of_more_than_five_points() -> None:
    report, baseline, golden = gate_inputs()
    failures = ev.gate(report, {**baseline, "recall@5": 0.5501}, golden)
    assert len(failures) == 1 and "recall@5" in failures[0]


def test_gate_fails_when_any_must_abstain_question_is_answered() -> None:
    _, baseline, rows = gate_inputs()
    rows[2]["response"] = answered([], [])
    report = {**ev.summarise(rows), "questions": len(rows)}
    failures = ev.gate(report, baseline, rows)
    assert any("abstention" in f and "q3" in f for f in failures)


def test_gate_fails_below_95_percent_citation_validity() -> None:
    _, baseline, rows = gate_inputs()
    report = {**ev.summarise(rows), "questions": len(rows)}
    assert any("citation validity" in f for f in ev.gate(report, baseline, rows))


@pytest.mark.parametrize("key,value", [
    ("recall@3", None), ("recall@5", float("nan")), ("recall@5", float("inf")),
    ("abstention_correctness", True), ("citation_validity", 1.1),
    ("citations", 0), ("questions", 2), ("must_abstain_questions", 0),
    ("per_question", []),
])
def test_gate_rejects_invalid_report(key: str, value: object) -> None:
    report, baseline, golden = gate_inputs()
    with pytest.raises(ValueError, match="candidate"):
        ev.gate({**report, key: value}, baseline, golden)


def test_gate_rejects_missing_or_mismatched_baseline() -> None:
    report, baseline, golden = gate_inputs()
    with pytest.raises(ValueError, match="baseline"):
        ev.gate(report, {}, golden)
    invalid_rows = [*baseline["per_question"][:2], {**baseline["per_question"][2], "id": "other"}]
    with pytest.raises(ValueError, match="baseline"):
        ev.gate(report, {**baseline, "per_question": invalid_rows}, golden)


@pytest.mark.parametrize("page", [24, "24"])
def test_match_inclusive_page_range_and_require_metadata(page: int | str) -> None:
    golden = {"source": RULES, "page": page}
    assert ev.passage_matches(golden, {**ref(RULES, "Section", 22), "page_end": 24})
    assert not ev.passage_matches(golden, ref(RULES, "Section", 22))
    assert not ev.passage_matches(golden, {"source": RULES, "page_end": 24})
    assert ev.citation_validity({
        "citations": [{**golden, "section": "Section"}],
        "retrieved": [{**ref(RULES, "Section", 22), "page_end": 24}],
    }) == 1.0


@pytest.mark.parametrize("page", [True, 0, -1, 2.5, "2-3", ""])
def test_load_golden_rejects_an_invalid_page(tmp_path: Path, page: object) -> None:
    path = tmp_path / "golden.jsonl"
    path.write_text(json.dumps({
        "id": "q1", "question": "What is the rule?", "relevant": [{"source": RULES, "page": page}],
    }), encoding="utf-8")
    with pytest.raises(ValueError, match=r"golden.jsonl:1: page"):
        ev.load_golden(path)


def test_load_golden_keeps_yaml_and_normalizes_jsonl(tmp_path: Path) -> None:
    assert len(ev.load_golden(ev.HERE / "golden.yaml")) == 21
    assert len(ev.load_golden(ev.HERE / "fixtures/golden.fixture.yaml")) == 6
    path = tmp_path / "golden.jsonl"
    path.write_text("\n" + json.dumps({
        "id": "q1", "question": "What is the rule?", "relevant": [{"source": RULES, "page": "24"}],
    }), encoding="utf-8")
    assert ev.load_golden(path)[0]["relevant"][0]["page"] == 24


def test_load_golden_reports_invalid_jsonl_line(tmp_path: Path) -> None:
    path = tmp_path / "golden.jsonl"
    path.write_text("\n{", encoding="utf-8")
    with pytest.raises(ValueError, match="golden.jsonl:2:"):
        ev.load_golden(path)


def test_rank_scores_match_overlapping_labels_independently_of_order() -> None:
    broad = {"source": RULES, "page": 24}
    precise = {"source": RULES, "page": 24, "section": "Target"}
    retrieved = [
        {**ref(RULES, "Target", 24), "chunk_id": "precise"},
        {**ref(RULES, "Other", 24), "chunk_id": "broad"},
    ]
    assert ev.rank_scores([broad, precise], retrieved) == (1.0, 1.0)
    assert ev.rank_scores([precise, broad, broad], retrieved) == (1.0, 1.0)
    assert ev.rank_scores([broad, precise], [retrieved[0], retrieved[0]])[1] < 1.0


def test_rank_scores_keep_first_relevant_raw_rank() -> None:
    relevant = [{"source": RULES, "page": "24"}]
    retrieved = [
        {**ref("other.pdf", "Other", 1), "chunk_id": f"miss-{i}"} for i in range(5)
    ] + [{**ref(RULES, "Target", 24), "chunk_id": "hit"}]
    assert ev.rank_scores(relevant, retrieved) == (1 / 6, 0.0)
