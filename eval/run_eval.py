#!/usr/bin/env python3
"""Score a running RAHBAR against a golden set, and gate CI on the result (section 5).

    python eval/run_eval.py --api http://<ingress>                 # your corpus
    python eval/run_eval.py --api ... --golden eval/fixtures/golden.fixture.yaml
    python eval/run_eval.py --api ... --update-baseline            # after a deliberate improvement

Exit code 0 for a pass, 1 for a failed threshold, and 2 for invalid or incomplete data.

Matching rules (docs/PIPELINE.md, "Evaluation method"): a golden passage matches a
retrieved chunk by source plus section prefix, or by clause number; a citation is valid
when a retrieved chunk has the same source and section (and page, when both give one).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from statistics import median

import httpx
import yaml

HERE = Path(__file__).resolve().parent

# The gate from section 5.4. Change these only with a reason written in docs/PIPELINE.md.
MAX_RECALL5_DROP = 0.05        # recall@5 may fall at most 5 points below the baseline
MIN_CITATION_VALIDITY = 0.95   # at least 95% of citations must match retrieved passages
REQUIRED_ABSTENTION = 1.0      # every must-abstain question must be declined


def _page(value: object) -> int | None:
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        try:
            value = int(value)
        except ValueError:
            return None
    return value if type(value) is int and value > 0 else None


def load_golden(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        records = []
        for line_number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                records.append((line_number, json.loads(line)))
            except ValueError as exc:
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
    else:
        data = yaml.safe_load(text)
        questions = data.get("questions") if isinstance(data, dict) else None
        if not isinstance(questions, list):
            raise ValueError(f"{path}: expected a questions list")
        records = list(enumerate(questions, 1))
    if not records:
        raise ValueError(f"{path}: no questions")

    seen = set()
    for number, question in records:
        where = f"{path}:{number}"
        if not isinstance(question, dict):
            raise ValueError(f"{where}: expected a question object")
        question_id = question.get("id")
        prompt = question.get("question")
        if not isinstance(question_id, str) or not question_id.strip() or question_id in seen:
            raise ValueError(f"{where}: missing or duplicate question ID")
        if not isinstance(prompt, str) or not 3 <= len(prompt.strip()) <= 500:
            raise ValueError(f"{where}: question must contain 3?500 characters")
        seen.add(question_id)
        kind = question.get("type", "ordinary")
        abstain = question.get("must_abstain", False)
        relevant = question.get("relevant", [])
        if not isinstance(kind, str) or not kind.strip() or type(abstain) is not bool:
            raise ValueError(f"{where}: invalid type or must_abstain flag")
        if not isinstance(relevant, list) or bool(relevant) == abstain:
            raise ValueError(f"{where}: only answerable questions must have relevance labels")
        for label in relevant:
            if not isinstance(label, dict) or not isinstance(label.get("source"), str) \
                    or not label["source"].strip():
                raise ValueError(f"{where}: relevance labels require a source")
            if "page" in label:
                page = _page(label["page"])
                if page is None:
                    raise ValueError(f"{where}: page must be a positive integer")
                label["page"] = page
            elif not (label.get("section") or label.get("clause")):
                raise ValueError(f"{where}: relevance label requires a page, section or clause")
    return [question for _, question in records]


def ask(client: httpx.Client, api: str, question: str) -> dict:
    """POST one question and return the AskResponse as a dict (see api/app/schemas.py)."""
    response = client.post(f"{api.rstrip('/')}/api/ask", json={"question": question})
    response.raise_for_status()
    result = response.json()
    if (not isinstance(result, dict) or type(result.get("answered_from_context")) is not bool
            or not all(isinstance(result.get(key), list)
                       and all(isinstance(item, dict) for item in result[key])
                       for key in ("retrieved", "citations"))
            or not isinstance(result.get("answer"), str)):
        raise ValueError("API returned an invalid evaluation response")
    if result["answered_from_context"] and not result["citations"]:
        raise ValueError("a grounded answer returned no citations")
    return result


_QUOTES = str.maketrans({"’": "'", "‘": "'", "�": "'", "`": "'"})


def _norm(text: str) -> str:
    """Sections compare without case, spacing, curly quotes or a trailing dot."""
    return " ".join(str(text).translate(_QUOTES).split()).rstrip(".:").casefold()


def _contains_page(ref: dict, value: object) -> bool:
    page, start = _page(value), _page(ref.get("page"))
    end = _page(ref["page_end"]) if ref.get("page_end") is not None else start
    return page is not None and start is not None and end is not None and start <= page <= end


def passage_matches(golden: dict, ref: dict) -> bool:
    """A retrieved chunk matches a golden passage when the source is the same and either
    its section starts with the golden section ("Tuition Fee" matches "Tuition Fee (w.e.f.
    Fall 2026 semester)", and a long section split over several chunks matches each of
    them), or the golden clause number is one of the chunk's clauses."""
    if _norm(ref.get("source", "")) != _norm(golden.get("source", "")):
        return False
    page = golden.get("page")
    if page is not None and not _contains_page(ref, page):
        return False
    section = _norm(golden.get("section", ""))
    if section and _norm(ref.get("section", "")).startswith(section):
        return True
    clause = str(golden.get("clause", "")).strip()
    if clause:
        return clause in [str(c).strip() for c in ref.get("clauses") or []]
    return page is not None and not section


def recall_at_k(relevant: list[dict], retrieved: list[dict], k: int) -> float | None:
    """Fraction of the relevant (source, section) pairs found in the top k retrieved.
    Return None when the question has no relevant passages (must-abstain questions)."""
    if not relevant:
        return None
    top = retrieved[:k]
    found = sum(1 for g in relevant if any(passage_matches(g, r) for r in top))
    return found / len(relevant)


def _citation_matches(citation: dict, ref: dict) -> bool:
    if _norm(citation.get("source", "")) != _norm(ref.get("source", "")):
        return False
    if _norm(citation.get("section", "")) != _norm(ref.get("section", "")):
        return False
    page = citation.get("page")
    return page is None or _contains_page(ref, page)


def citation_validity(response: dict) -> float | None:
    """Fraction of the response's citations that match a passage in response['retrieved'].
    Return None when there are no citations."""
    citations = response.get("citations") or []
    if not citations:
        return None
    retrieved = response.get("retrieved") or []
    valid = sum(1 for c in citations if any(_citation_matches(c, r) for r in retrieved))
    return valid / len(citations)


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def rank_scores(relevant: list[dict], retrieved: list[dict]) -> tuple[float, float]:
    """Return reciprocal rank and binary nDCG@5, with one hit per gold identity.

    In rank order, augment the matching to cover this hit whenever possible.
    This preserves higher-discount hits while allowing them to switch labels.
    """
    labels = {
        (_norm(label["source"]), _norm(label.get("section", "")),
         str(label.get("clause", "")).strip(), _page(label.get("page"))): label
        for label in relevant
    }
    seen = set()
    assigned: dict[tuple, int] = {}
    matches: dict[int, set[tuple]] = {}

    def assign(rank: int, visited: set[tuple]) -> bool:
        for key in matches[rank] - visited:
            visited.add(key)
            if key not in assigned or assign(assigned[key], visited):
                assigned[key] = rank
                return True
        return False

    reciprocal = gain = 0.0
    for rank, ref in enumerate(retrieved, 1):
        identity = ref.get("chunk_id") or (
            _norm(ref.get("source", "")), _norm(ref.get("section", "")),
            _page(ref.get("page")), _page(ref.get("page_end")),
        )
        if identity in seen:
            continue
        seen.add(identity)
        keys = {key for key, label in labels.items() if passage_matches(label, ref)}
        if keys and not reciprocal:
            reciprocal = 1.0 / rank
        if rank <= 5 and keys:
            matches[rank] = keys
            if assign(rank, set()):
                gain += 1 / math.log2(rank + 1)
        if rank >= 5 and reciprocal:
            break
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(len(labels), 5) + 1))
    return reciprocal, gain / ideal if ideal else 0.0


def summarise(rows: list[dict]) -> dict:
    """Overall recall@3, recall@5, citation validity and abstention correctness, plus
    both recall metrics broken down by question type. This dict becomes results.json."""
    per_question = []
    r3s: list[float] = []
    r5s: list[float] = []
    by_type: dict[str, list[tuple[float, float]]] = {}
    ranks: list[float] = []
    ndcgs: list[float] = []
    durations = sorted(row["seconds"] for row in rows if row.get("seconds") is not None)
    cited = valid = 0
    abstain_total = abstain_ok = 0
    answerable = answered = 0
    expect_total = expect_hit = 0
    for row in rows:
        resp = row["response"]
        retrieved = resp.get("retrieved") or []
        r3 = recall_at_k(row["relevant"], retrieved, 3)
        r5 = recall_at_k(row["relevant"], retrieved, 5)
        rank = ndcg = None
        if r3 is not None and r5 is not None:
            rank, ndcg = rank_scores(row["relevant"], retrieved)
            ranks.append(rank)
            ndcgs.append(ndcg)
            r3s.append(r3)
            r5s.append(r5)
            by_type.setdefault(row["type"], []).append((r3, r5))
        citations = resp.get("citations") or []
        cv = citation_validity(resp)
        if cv is not None:
            cited += len(citations)
            valid += round(cv * len(citations))
        answered_from_context = bool(resp.get("answered_from_context"))
        if row["must_abstain"]:
            abstain_total += 1
            abstain_ok += not answered_from_context
        else:
            answerable += 1
            answered += answered_from_context
        hit = None
        if row.get("expect") and not row["must_abstain"]:
            expect_total += 1
            hit = str(row["expect"]).casefold() in str(resp.get("answer", "")).casefold()
            expect_hit += hit
        per_question.append({
            "id": row["id"], "type": row["type"], "must_abstain": row["must_abstain"],
            "recall@3": r3, "recall@5": r5, "citation_validity": cv,
            "reciprocal_rank": rank, "nDCG@5": ndcg,
            "answered_from_context": answered_from_context, "confidence": resp.get("confidence"),
            "abstention_correct": (not answered_from_context) if row["must_abstain"] else None,
            "expect_found": hit, "cached": bool(resp.get("cached")),
            "top_score": retrieved[0].get("score") if retrieved else None,
            "retrieved": [f"{r.get('source')} / {r.get('section')}" for r in retrieved],
            "answer": resp.get("answer"), "seconds": row.get("seconds"),
            "provider": resp.get("provider"), "request_id": resp.get("request_id"),
        })
    return {
        "recall@3": _mean(r3s),
        "recall@5": _mean(r5s),
        "MRR": _mean(ranks),
        "nDCG@5": _mean(ndcgs),
        "latency_p50_seconds": median(durations) if durations else None,
        "latency_p95_seconds": durations[math.ceil(0.95 * len(durations)) - 1]
        if durations else None,
        "recall@3_by_type": {t: {"recall@3": _mean([r3 for r3, _ in scores]),
                                 "questions": len(scores)}
                             for t, scores in sorted(by_type.items())},
        "recall@5_by_type": {t: {"recall@5": _mean([r5 for _, r5 in scores]),
                                 "questions": len(scores)}
                             for t, scores in sorted(by_type.items())},
        "citation_validity": round(valid / cited, 4) if cited else None,
        "citations": cited,
        "abstention_correctness": round(abstain_ok / abstain_total, 4) if abstain_total
        else None,
        "must_abstain_questions": abstain_total,
        "answer_rate_on_answerable": round(answered / answerable, 4) if answerable else None,
        "expect_found_rate": round(expect_hit / expect_total, 4) if expect_total else None,
        "per_question": per_question,
    }


def _rate(report: dict, key: str, label: str) -> float:
    value = report.get(key)
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError(f"{label}: {key} must be a finite number between 0 and 1")
    return value


def _verify_samples(report: dict, golden: list[dict], label: str) -> None:
    expected = {q["id"]: q.get("must_abstain", False) for q in golden}
    rows = report.get("per_question")
    actual = {}
    if not isinstance(rows, list):
        raise ValueError(f"{label}: missing per-question results")
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError(f"{label}: invalid per-question result")
        question_id = row["id"]
        abstain = row.get("must_abstain")
        if question_id in actual or type(abstain) is not bool:
            raise ValueError(f"{label}: duplicate question ID or invalid abstention flag")
        actual[question_id] = abstain
        if not abstain:
            _rate(row, "recall@3", f"{label} {question_id}")
            _rate(row, "recall@5", f"{label} {question_id}")
        elif type(row.get("answered_from_context")) is not bool:
            raise ValueError(f"{label} {question_id}: missing abstention result")
    if (actual != expected or type(report.get("questions")) is not int
            or report["questions"] != len(expected)):
        raise ValueError(f"{label}: question IDs, flags or count differ from the golden set")
    abstain_count = sum(expected.values())
    if (not 0 < abstain_count < len(expected)
            or type(report.get("must_abstain_questions")) is not int
            or report["must_abstain_questions"] != abstain_count):
        raise ValueError(f"{label}: inconsistent or insufficient scoring samples")


def gate(results: dict, baseline: dict, golden: list[dict]) -> list[str]:
    """Check A02 thresholds after proving the reports cover the expected question set."""
    _verify_samples(results, golden, "candidate")
    _verify_samples(baseline, golden, "baseline")
    _rate(results, "recall@3", "candidate")
    recall5 = _rate(results, "recall@5", "candidate")
    anchor = _rate(baseline, "recall@5", "baseline")
    abstention = _rate(results, "abstention_correctness", "candidate")
    validity = _rate(results, "citation_validity", "candidate")
    if type(results.get("citations")) is not int or results["citations"] <= 0:
        raise ValueError("candidate: no citation samples")
    failures = []
    if recall5 < anchor - MAX_RECALL5_DROP - 1e-9:
        failures.append(f"recall@5 {recall5:.3f} is more than {MAX_RECALL5_DROP:.0%} below "
                        f"the baseline {anchor:.3f}")
    wrong = [q["id"] for q in results["per_question"]
             if q["must_abstain"] and q["answered_from_context"]]
    if abstention < REQUIRED_ABSTENTION or wrong:
        failures.append(f"abstention correctness {abstention:.0%}: must-abstain questions "
                        f"answered from context: {', '.join(wrong)}")
    if validity < MIN_CITATION_VALIDITY:
        failures.append(f"citation validity {validity:.1%} is below {MIN_CITATION_VALIDITY:.0%}")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate RAHBAR against a golden set.")
    parser.add_argument("--api", required=True, help="base URL, e.g. http://192.168.49.2")
    parser.add_argument("--host", help="Host header, when your Ingress rule names a host")
    parser.add_argument("--golden", type=Path, default=HERE / "golden.yaml")
    parser.add_argument("--baseline", type=Path, default=HERE / "baseline.json")
    parser.add_argument("--out", type=Path, default=HERE / "results.json")
    parser.add_argument("--update-baseline", action="store_true",
                        help="write these results as the new baseline")
    parser.add_argument("--timeout", type=float, default=180.0,
                        help="per-request timeout in seconds (default: 180)")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    if args.out.resolve() == args.baseline.resolve():
        parser.error("--out and --baseline must be different files")

    try:
        questions = load_golden(args.golden)
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        if not isinstance(baseline, dict):
            raise ValueError("baseline must be a JSON object")
        _verify_samples(baseline, questions, "baseline")
        _rate(baseline, "recall@5", "baseline")
        rows = []
        headers = {"Host": args.host} if args.host else {}
        with httpx.Client(timeout=args.timeout, headers=headers) as client:
            for q in questions:
                started = time.perf_counter()
                try:
                    response = ask(client, args.api, q["question"])
                except (httpx.HTTPError, ValueError) as exc:
                    raise ValueError(f"question {q['id']}: {exc}") from exc
                elapsed = round(time.perf_counter() - started, 4)
                rows.append({
                    "id": q["id"], "type": q.get("type", "ordinary"),
                    "must_abstain": q.get("must_abstain", False),
                    "relevant": q.get("relevant", []), "expect": q.get("expect"),
                    "response": response, "seconds": elapsed,
                })
                print(f"  {q['id']:<5} {elapsed:>6.2f}s  {q['question'][:60]}")

        results = summarise(rows)
        results["golden"] = str(args.golden)
        results["questions"] = len(rows)
        failures = gate(results, baseline, questions)
        args.out.write_text(json.dumps(results, indent=2, allow_nan=False), encoding="utf-8")
        print(f"\nresults written to {args.out}")
        if failures:
            print("\nGATE FAILED")
            for message in failures:
                print(f"  - {message}")
            return 1
        if args.update_baseline:
            args.baseline.write_text(json.dumps(results, indent=2, allow_nan=False), encoding="utf-8")
            print(f"baseline updated: {args.baseline}")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"GATE ERROR: {exc}", file=sys.stderr)
        return 2

    print("\ngate passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
