"""A03 model evaluation, release policy, traces, and coverage analysis."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import statistics
import time
import uuid
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from .run_eval import ask, load_golden, rank_scores, recall_at_k, summarise

SHARED_SETTINGS = {'floor', 'min_confidence', 'temperature', 'context_limit',
                   'token_limit', 'cache_enabled'}
METRICS = {
    "embedding.gap", "embedding.p95_seconds", "embedding.max_repeat_delta",
    "retrieval.recall@3", "retrieval.recall@5", "retrieval.MRR", "retrieval.nDCG@5",
    "robustness.recall@5_drop", "generation.citation_validity",
    "generation.abstention_correctness", "generation.faithfulness",
    "generation.latency_p95_seconds",
}
STOP = set("a an the is are does do how what who when where which from for can i my to in of "
           "on at must should may be with about could much students student need require".split())
MODEL_PROVIDER = "ollama"
HEX = re.compile(r"^[a-f0-9]{64}$")


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
                        + "\n", encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value: Any) -> float:
    if type(value) not in (int, float):
        raise ValueError('missing or nonnumeric metric')
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError('metric is outside numeric range') from exc
    if not math.isfinite(result):
        raise ValueError('nonfinite metric')
    return result


def percentile(values: list[float], q: float) -> float | None:
    return sorted(values)[max(0, math.ceil(q * len(values)) - 1)] if values else None


def overlap(left: Counter, right: Counter) -> float:
    length = math.sqrt(sum(v * v for v in left.values()) * sum(v * v for v in right.values()))
    return sum(value * right[key] for key, value in left.items()) / length if length else 0.0


def terms(query: str) -> Counter:
    return Counter(token for token in re.findall(r"\b[\w]+\b", query.casefold())
                   if token not in STOP)


def coverage(queries: Path, golden: Path, updated: Path, threshold: float) -> dict:
    if not 0 < threshold <= 1:
        raise ValueError("coverage threshold must belong to (0, 1]")
    sample = read(queries)
    if Counter(item["group"] for item in sample) != {"in-domain": 28, "uncovered": 12}:
        raise ValueError("coverage dataset must be 28 in-domain and 12 uncovered queries")
    stages = {}
    for name, source in (("before", golden), ("after", updated)):
        corpus = [(row["id"], terms(row["question"])) for row in load_golden(source)
                  if not row["must_abstain"]]
        if not corpus:
            raise ValueError("no answerable golden questions")
        rows = []
        for item in sample:
            query = terms(item["query"])
            score, key = max((overlap(query, subject), key) for key, subject in corpus)
            rows.append({**item, "closest_id": key, "similarity": round(score, 6),
                         "covered": score >= threshold})
        stages[name] = {
            "golden_sha256": fingerprint(source), "rows": rows,
            "coverage_rate": sum(row["covered"] for row in rows) / len(rows),
            "by_group": {key: sum(row["covered"] for row in rows if row["group"] == key)
                         / sum(row["group"] == key for row in rows)
                         for key in ("in-domain", "uncovered")},
            "below_threshold": sum(not row["covered"] for row in rows),
            "uncovered_by_topic": {topic: [row['query'] for row in rows
                                             if not row['covered'] and row['topic'] == topic]
                                   for topic in sorted({row['topic'] for row in rows
                                                       if not row['covered']})},
            "median_nearest": statistics.median(row["similarity"] for row in rows),
        }
    return {"timestamp": utc(), "method": "lexical TF cosine; separate from Ollama evaluation",
            "threshold": threshold, "sample_sha256": fingerprint(queries), **stages}


def golden_audit(path: Path) -> dict:
    rows = load_golden(path)
    counts = Counter(row.get("author_type", "unspecified") for row in rows)
    labels_with_pages = sum(bool(row["relevant"]) and all(ref.get("page")
                                                          for ref in row["relevant"])
                            for row in rows)
    humans = sum(row.get("author_type") == "human"
                 and bool(str(row.get("author") or "").strip()) for row in rows)
    reviewed = sum(row.get("author_type") == "synthetic"
                   and bool(str(row.get("reviewed_by") or "").strip())
                   and bool(str(row.get("review_note") or "").strip()) for row in rows)
    hard = sum(row.get("type") == "hard" for row in rows)
    abstention = sum(row["must_abstain"] for row in rows)
    return {"questions": len(rows), "with_doc_page_ground_truth": labels_with_pages,
            "hard": hard, "unanswerable": abstention, "authorship": dict(counts),
            "human_written": humans, "synthetic_human_reviewed": reviewed,
            "passed": (len(rows) >= 25 and labels_with_pages >= 15 and hard >= 5
                       and abstention >= 5 and humans >= 8 and reviewed >= 8
                       and set(counts) <= {"human", "synthetic"})}


def _models(http: httpx.Client, ollama: str, names: list[str]) -> dict[str, str]:
    result = http.get(f"{ollama}/api/tags")
    result.raise_for_status()
    available = {
        row["name"]: row.get("digest", "")
        for row in result.json().get("models", []) if isinstance(row.get("name"), str)
    }
    resolved = {name: available.get(name) or available.get(f"{name}:latest") for name in names}
    if any(not digest or not HEX.fullmatch(digest) for digest in resolved.values()):
        missing = [name for name, digest in resolved.items() if not digest]
        raise ValueError(f"Ollama model digests unavailable: {', '.join(missing or names)}")
    return {name: str(digest) for name, digest in resolved.items()}


def _embed(http: httpx.Client, ollama: str, model: str, body: list[str]) -> list[list[float]]:
    result = http.post(f"{ollama}/api/embed",
                       json={"model": model, "input": body, "truncate": False})
    result.raise_for_status()
    vectors = result.json()["embeddings"]
    if (len(vectors) != len(body) or not vectors or not vectors[0]
            or any(len(vector) != len(vectors[0]) for vector in vectors)):
        raise ValueError("Ollama returned incompatible embedding rows")
    return [[number(value) for value in vector] for vector in vectors]


def _similarity(left: list[float], right: list[float]) -> float:
    denominator = math.hypot(*left) * math.hypot(*right)
    if not denominator:
        raise ValueError("zero embedding")
    return sum(x * y for x, y in zip(left, right, strict=True)) / denominator


def embeddings(http: httpx.Client, ollama: str, model: str, source: Path) -> dict:
    sample = read(source)
    counts = Counter(row["type"] for row in sample)
    if set(counts) != {"paraphrase", "unrelated"} or min(counts.values()) < 15:
        raise ValueError("each embedding class must contain at least 15 pairs")
    rows = []
    for pair in sample:
        text = [pair["left"], pair["right"]]
        before = time.perf_counter()
        first = _embed(http, ollama, model, text)
        elapsed = time.perf_counter() - before
        repeated = _embed(http, ollama, model, text)
        rows.append({**pair, "cosine": _similarity(*first), "seconds": elapsed,
                     'seconds_per_input': elapsed / len(text),
                     'repeat_delta': max(abs(x - y) for a, b in zip(first, repeated, strict=True)
                                         for x, y in zip(a, b, strict=True))})
    averages = {kind: statistics.mean(row["cosine"] for row in rows if row["type"] == kind)
                for kind in counts}
    return {"mean_by_type": averages, "gap": averages["paraphrase"] - averages["unrelated"],
            'p50_seconds': statistics.median(row['seconds'] for row in rows),
            'p50_seconds_per_input': statistics.median(row['seconds_per_input'] for row in rows),
            "p95_seconds": percentile([row["seconds"] for row in rows], .95),
            "max_repeat_delta": max(row["repeat_delta"] for row in rows), "samples": rows}


def typos(question: str, seed: random.Random) -> str:
    words = re.findall(r"\b[a-zA-Z]{6,}\b", question)
    if not words:
        return question
    word = seed.choice(words)
    choices = [i for i in range(1, len(word) - 2) if word[i] != word[i + 1]]
    if not choices:
        return question
    i = seed.choice(choices)
    return question.replace(word, word[:i] + word[i + 1] + word[i] + word[i + 2:], 1)


def _responses(http: httpx.Client, endpoint: str, golden: list[dict], seed: int,
               noise: bool) -> list[dict]:
    rng = random.Random(seed)
    results = []
    for question in golden:
        query = typos(question["question"], rng) if noise else question["question"]
        before = time.perf_counter()
        response = ask(http, endpoint, query)
        if response["provider"] != MODEL_PROVIDER or not response.get("trace_id"):
            raise ValueError("evaluation needs the audited Ollama provider")
        if response.get("cached"):
            raise ValueError("evaluation requires CACHE_ENABLED=false")
        results.append({**question, "query": query, "seconds": time.perf_counter() - before,
                        "response": response})
    return results


def _noisy_retrieval(golden: list[dict], seed: int,
                     retrieve: Callable[[str], list[dict]]) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    rows = []
    metrics: dict[str, list[float]] = {
        key: [] for key in ("recall@3", "recall@5", "MRR", "nDCG@5")}
    for case in golden:
        query = typos(case["question"], rng)
        retrieved = retrieve(query)
        rows.append({**case, "query": query, "retrieved": retrieved})
        if not case["must_abstain"]:
            r3 = recall_at_k(case["relevant"], retrieved, 3)
            r5 = recall_at_k(case["relevant"], retrieved, 5)
            mrr, ndcg = rank_scores(case["relevant"], retrieved)
            assert r3 is not None and r5 is not None
            for key, value in zip(metrics, (r3, r5, mrr, ndcg), strict=True):
                metrics[key].append(value)
    return rows, {key: round(statistics.mean(values), 4) for key, values in metrics.items()}


def _evaluation_identity(http: httpx.Client, endpoint: str, trace_dir: Path,
                         samples: list[dict], embed_model: str, llm: str, top_k: int,
                         digest: str, seed: int) -> tuple[str, str, dict]:
    ready = http.get(f"{endpoint}/readyz")
    ready.raise_for_status()
    traces = {event["trace_id"]: event for event in trace_rows(trace_dir)}
    collections = set()
    configs = {}
    for sample in samples:
        response = sample["response"]
        event = traces.get(response["trace_id"])
        if not event or not event.get("collection"):
            raise ValueError(f"missing collection trace for {sample['id']}")
        fallback = event.get("fallback")
        if fallback not in (None, "schema", "citations"):
            raise ValueError(f"infrastructure fallback {fallback} for {sample['id']}")
        sample["generation_fallback"] = fallback
        if (event.get("embed_model"), event.get("generation_model"), event.get("top_k")) != (
                embed_model, llm, top_k):
            raise ValueError("runtime model or top-k differs from the declared configuration")
        if any(attempt.get('parameters', {}).get('options', {}).get('seed') != seed
               for attempt in event['prompt_attempts']):
            raise ValueError('runtime Ollama generation seed differs from the report seed')
        if event.get('embed_digest') != digest or not HEX.fullmatch(
                event.get('index_fingerprint') or ''):
            raise ValueError('collection embedding digest or fingerprint is missing or invalid')
        shared = event.get('settings')
        if not isinstance(shared, dict) or set(shared) != SHARED_SETTINGS or shared['cache_enabled']:
            raise ValueError('remote settings missing or cache enabled')
        configs[json.dumps(shared, sort_keys=True)] = shared
        collections.add((event['collection'], event['index_fingerprint']))
    if len(collections) != 1 or len(configs) != 1:
        raise ValueError('serving collection or shared settings changed during the run')
    collection, index = collections.pop()
    return collection, index, configs.popitem()[1]


def _manual(path: Path | None, rows: list[dict]) -> tuple[float | None, int]:
    if path is None:
        return None, 0
    labels = read(path)
    if not isinstance(labels, list) or len(labels) < 8:
        raise ValueError("faithfulness requires at least eight human labels")
    seen = set()
    expected = {row["id"]: row["response"] for row in rows}
    for item in labels:
        key = item["id"]
        response = expected.get(key)
        if (key in seen or not response or not response["answered_from_context"]
                or type(item.get("faithful")) is not bool or not item.get("reviewer")
                or not item.get("rationale")
                or item.get("review_provenance") == "ai_draft"
                or item.get("human_confirmed") is False
                or str(item.get("reviewer", "")).lower().startswith("ai-assisted")
                or hashlib.sha256(response["answer"].encode()).hexdigest()
                != item.get("answer_sha256") or response["citations"] != item.get("citations")):
            raise ValueError(f"missing, duplicate or mismatched human review for {key}")
        seen.add(key)
    return statistics.mean(item["faithful"] for item in labels), len(labels)


def evaluate(args: argparse.Namespace, destination: Path, *,
             noise_retriever: Callable[[str], list[dict]] | None = None) -> dict:
    summary: dict[str, Any] = {"timestamp": utc(), "status": "BLOCKED",
                               "mode": "ollama", "seed": args.seed,
                               "configuration": {"top_k": args.top_k}}
    try:
        golden = load_golden(args.golden)
        if len(golden) < 25:
            raise ValueError("A03 needs at least 25 questions")
        summary['golden_audit'] = golden_audit(args.golden)
        summary.update(golden_sha256=fingerprint(args.golden),
                       pairs_sha256=fingerprint(args.pairs))
        with httpx.Client(timeout=180, trust_env=False) as http:
            url, endpoint = args.ollama.rstrip("/"), args.api.rstrip("/")
            models = _models(http, url, [args.embed_model, args.llm])
            summary["models"] = models
            response = http.get(f"{endpoint}/readyz")
            response.raise_for_status()
            summary["embedding"] = embeddings(http, url, args.embed_model, args.pairs)
            ordinary = _responses(http, endpoint, golden, args.seed, False)
            if noise_retriever is None:
                noisy = _responses(http, endpoint, golden, args.seed, True)
                noisy_metrics = summarise(noisy)
                traced = ordinary + noisy
            else:
                noisy, noisy_metrics = _noisy_retrieval(golden, args.seed, noise_retriever)
                traced = ordinary
            (summary['collection'], summary['index_fingerprint'],
             summary['shared_settings']) = _evaluation_identity(
                http, endpoint, args.traces, traced,
                args.embed_model, args.llm, args.top_k, models[args.embed_model], args.seed)
            if models != _models(http, url, [args.embed_model, args.llm]):
                raise ValueError("Ollama model digests changed during evaluation")
        normal = summarise(ordinary)
        summary["retrieval"] = {key: normal[key] for key in ("recall@3", "recall@5", "MRR", "nDCG@5")}
        summary["robustness"] = {"method": ("seeded adjacent-letter typos; retrieval only" if noise_retriever
                                            else "seeded adjacent-letter typos"),
                                 "noisy_retrieval": {key: noisy_metrics[key]
                                                     for key in summary["retrieval"]},
                                 'delta_noisy_minus_clean': {key: noisy_metrics[key] - normal[key]
                                                             for key in summary['retrieval']},
                                 'recall@5_drop': normal['recall@5'] - noisy_metrics['recall@5']}
        summary["generation"] = {key: normal[key] for key in (
            "citation_validity", "abstention_correctness", "latency_p50_seconds",
            "latency_p95_seconds", "answer_rate_on_answerable")}
        unanswerable = [row for row in ordinary if row["must_abstain"]]
        if unanswerable:
            summary["generation"]["abstention_correctness"] = round(sum(
                not row["response"]["answered_from_context"] and not row["generation_fallback"]
                for row in unanswerable) / len(unanswerable), 4)
        summary["generation"]["guarded_fallbacks"] = sum(
            row["generation_fallback"] is not None for row in ordinary)
        summary['samples'] = {'clean': ordinary, 'noisy': noisy}
        faithfulness, count = _manual(args.human_labels, ordinary)
        summary["generation"].update(faithfulness=faithfulness, human_labels=count)
        summary["status"] = "COMPLETE" if count else "PARTIAL"
    except (OSError, httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        summary["error"] = f"{type(exc).__name__}: {exc}"
    write(destination, summary)
    return summary


def decide(baseline: dict, candidate: dict, policy: dict) -> dict:
    outcomes = []
    comparable = ("seed", "golden_sha256", "pairs_sha256", "models", "index_fingerprint", "shared_settings")
    errors = []
    if any(baseline.get(k) is None or baseline.get(k) != candidate.get(k) for k in comparable):
        errors.append("baseline and candidate evidence are missing or incomparable")
    baseline_config, candidate_config = baseline.get("configuration"), candidate.get("configuration")
    if (not isinstance(baseline_config, dict) or not isinstance(candidate_config, dict)
            or set(baseline_config) != {"top_k"} or set(candidate_config) != {"top_k"}
            or any(type(config["top_k"]) is not int or config["top_k"] < 1
                   for config in (baseline_config, candidate_config))
            or baseline_config["top_k"] == candidate_config["top_k"]):
        errors.append("a valid top_k change is the only supported candidate difference")
    if any(run.get("status") != "COMPLETE" or run.get("mode") != "ollama"
           for run in (baseline, candidate)):
        errors.append("both reports must contain complete Ollama runs and faithfulness review")
    if any(not isinstance(run.get('golden_audit'), dict)
           or run['golden_audit'].get('passed') is not True for run in (baseline, candidate)):
        errors.append('both datasets must meet the golden authorship and review requirements')
    rules = policy.get('metrics')
    if not isinstance(rules, dict) or set(rules) != METRICS:
        return {"timestamp": utc(), "passed": False, "checks": [],
                "errors": errors + ["every required policy metric must be specified exactly once"]}
    if any(not isinstance(candidate.get(key), str) or not HEX.fullmatch(candidate[key])
           for key in ('golden_sha256', 'pairs_sha256', 'index_fingerprint')):
        errors.append('invalid evidence fingerprints')
    for metric, rule in sorted(rules.items()):
        level, field = metric.split(".", 1)
        row: dict[str, Any] = {"metric": metric, "passed": False}
        outcomes.append(row)
        try:
            original, proposed = (number(run[level][field]) for run in (baseline, candidate))
            if not isinstance(rule, dict) or not rule or set(rule) - {"min", "max", "max_drop"}:
                raise ValueError("rule must define min, max or max_drop")
            limits = {key: number(value) for key, value in rule.items()}
            if ("min" in limits and "max" in limits and limits["min"] > limits["max"]
                    or limits.get("max_drop", 0) < 0):
                raise ValueError("inconsistent release limits")
            if metric in {"generation.citation_validity", "generation.abstention_correctness",
                          "generation.faithfulness", "retrieval.MRR", "retrieval.nDCG@5",
                          "retrieval.recall@3", "retrieval.recall@5"} and not (
                              0 <= original <= 1 and 0 <= proposed <= 1):
                raise ValueError("rate outside [0,1]")
            if (metric.endswith(('_seconds', '_delta')) and min(original, proposed) < 0
                    or metric in {'embedding.gap', 'robustness.recall@5_drop'}
                    and (abs(original) > (2 if metric == 'embedding.gap' else 1)
                         or abs(proposed) > (2 if metric == 'embedding.gap' else 1))):
                raise ValueError('metric outside its measurement range')
            checks = {"min": proposed >= limits.get("min", -math.inf),
                      "max": proposed <= limits.get("max", math.inf),
                      "max_drop": original - proposed <= limits.get("max_drop", math.inf) + 1e-12}
            row.update(baseline=original, candidate=proposed, limits=limits,
                       passed=all(checks[name] for name in limits),
                       failed=[name for name in limits if not checks[name]])
        except (ValueError, TypeError, KeyError) as exc:
            row["error"] = str(exc)
    return {"timestamp": utc(), "passed": not errors and all(row["passed"] for row in outcomes),
            "checks": outcomes, "errors": errors, "candidate_configuration": candidate_config,
            'collection': candidate.get('collection'),
            'baseline_collection': baseline.get('collection'),
            'baseline_configuration': baseline_config,
            'index_fingerprint': candidate.get('index_fingerprint'),
            'models': candidate.get('models'),
            'shared_settings': candidate.get('shared_settings')}


def compare(first: dict, second: dict) -> dict:
    outcome: dict[str, Any] = {"timestamp": utc(), "first_status": first["status"],
                               "second_status": second["status"], "delta_second_minus_first": {}}
    for key in sorted(METRICS | {"generation.latency_p50_seconds"}):
        level, field = key.split(".", 1)
        try:
            outcome["delta_second_minus_first"][key] = (
                number(second[level][field]) - number(first[level][field]))
        except (KeyError, TypeError, ValueError):
            outcome["delta_second_minus_first"][key] = None
    return outcome


def trace_rows(root: Path) -> list[dict]:
    result = []
    for path in sorted(root.glob("*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for number_, line in enumerate(stream, 1):
                if not line.endswith("\n"):
                    continue  # a writer may be appending its last event
                try:
                    result.append(json.loads(line))
                except ValueError as exc:
                    raise ValueError(f"{path.name}:{number_}: invalid trace JSON") from exc
    return result


def trace_summary(rows: list[dict], start: str, until: str) -> dict:
    left, right = (datetime.fromisoformat(value) for value in (start, until))
    if left.tzinfo is None or right.tzinfo is None or left >= right:
        raise ValueError("use increasing timestamps with timezone offsets")
    window = [row for row in rows if left <= datetime.fromisoformat(row["timestamp"]) < right]
    scores = [number(row["retrieved"][0]["score"]) for row in window if row.get("retrieved")]
    counts = Counter("below_0.4" if score < .4 else "0.4_to_0.6" if score < .6
                     else "0.6_to_0.8" if score < .8 else "0.8_or_above" for score in scores)
    stages = sorted({stage for row in window for stage in row.get("latency_ms", {})})
    return {"start": start, "until": until, "queries": len(window),
            "top1_score_distribution": dict(counts), "top1_p50": percentile(scores, .5),
            "abstention_rate": (sum(bool(row.get("abstention")) for row in window) /
                                len(window) if window else None),
            "cache_hit_rate": (sum(row.get("cache") == "hit" for row in window) /
                               len(window) if window else None),
            "injected_passages": sum(len(row.get("injection", [])) for row in window),
            "p95_ms": {stage: percentile([number(row["latency_ms"][stage]) for row in window
                                          if stage in row.get("latency_ms", {})], .95)
                       for stage in stages}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    coverage_args = commands.add_parser("coverage")
    for name in ("queries", "golden", "updated", "output"):
        coverage_args.add_argument(f"--{name}", type=Path, required=True)
    coverage_args.add_argument('--threshold', type=float, default=.40)
    coverage_args.add_argument('--min-coverage', type=float, default=.85)
    dataset = commands.add_parser('golden-audit')
    dataset.add_argument('--golden', type=Path, required=True)
    dataset.add_argument('--output', type=Path, required=True)
    model = commands.add_parser('evaluate')
    for name in ("golden", "pairs", "traces"):
        model.add_argument(f"--{name}", type=Path, required=True)
    model.add_argument("--human-labels", type=Path)
    model.add_argument("--output-dir", type=Path, default=Path("eval/results"))
    model.add_argument("--api", default="http://127.0.0.1:8000")
    model.add_argument("--ollama", default="http://127.0.0.1:11434")
    model.add_argument("--embed-model", default="nomic-embed-text")
    model.add_argument("--llm", default="llama3.2:3b")
    model.add_argument("--top-k", type=int, default=5)
    model.add_argument("--seed", type=int, default=3083)
    model.add_argument("--runs", type=int, choices=(1, 2), default=2)
    comparison = commands.add_parser('compare')
    for name in ('first', 'second', 'output'):
        comparison.add_argument(f'--{name}', type=Path, required=True)
    review = commands.add_parser('review')
    for name in ("report", "output"):
        review.add_argument(f"--{name}", type=Path, required=True)
    review.add_argument("--labels", type=Path)
    release = commands.add_parser("gate")
    for name in ("baseline", "candidate", "policy", "output"):
        release.add_argument(f"--{name}", type=Path, required=True)
    traces = commands.add_parser("trace")
    traces.add_argument("directory", type=Path)
    traces.add_argument("--id")
    traces.add_argument("--start")
    traces.add_argument("--until")
    args = parser.parse_args()
    if args.action == "coverage":
        if not 0 < args.min_coverage <= 1:
            parser.error('--min-coverage must belong to (0,1]')
        outcome = coverage(args.queries, args.golden, args.updated, args.threshold)
        outcome['minimum_coverage'] = args.min_coverage
        outcome['passed'] = outcome['after']['coverage_rate'] >= args.min_coverage
        write(args.output, outcome)
        print(json.dumps({name: outcome[name]['coverage_rate'] for name in ('before', 'after')}))
        return int(not outcome['passed'])
    elif args.action == 'golden-audit':
        outcome = golden_audit(args.golden)
        write(args.output, outcome)
        print(json.dumps(outcome))
        return int(not outcome['passed'])
    elif args.action == "evaluate":
        reports, statuses = [], []
        for _ in range(args.runs):
            stem = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            path = args.output_dir / f"a03-k{args.top_k}-seed{args.seed}-{stem}.json"
            report = evaluate(args, path)
            reports.append(report)
            statuses.append(report['status'])
            print(f"{report['status']} {path}")
            if 'retrieval' in report:
                print(json.dumps({key: report.get(key) for key in
                                  ('retrieval', 'generation', 'robustness')}, sort_keys=True))
        if len(reports) == 2:
            write(args.output_dir / f'a03-k{args.top_k}-repeat-{stem}.json', compare(*reports))
        return int(any(status != 'COMPLETE' for status in statuses))
    elif args.action == 'compare':
        write(args.output, compare(read(args.first), read(args.second)))
    elif args.action == 'review':
        report = read(args.report)
        if report["status"] not in {"PARTIAL", "COMPLETE"} or report["mode"] != "ollama":
            parser.error("a review requires actual model answers")
        rows = report["samples"]["clean"]
        if args.labels:
            faithfulness, count = _manual(args.labels, rows)
            report["generation"].update(faithfulness=faithfulness, human_labels=count)
            report.update(status="COMPLETE", review_sha256=fingerprint(args.labels),
                          reviewed_report_sha256=fingerprint(args.report))
            write(args.output, report)
        else:
            write(args.output, [
                {"id": row["id"], "answer": row["response"]["answer"],
                 "answer_sha256": hashlib.sha256(row["response"]["answer"].encode()).hexdigest(),
                 "citations": row["response"]["citations"], "faithful": None,
                 "reviewer": "", "rationale": ""}
                for row in rows if row["response"]["answered_from_context"]
            ])
    elif args.action == "gate":
        try:
            outcome = decide(read(args.baseline), read(args.candidate), read(args.policy))
        except (ValueError, OSError, TypeError, AttributeError) as exc:
            outcome = {"timestamp": utc(), "passed": False, "errors": [str(exc)], "checks": []}
        write(args.output, outcome)
        print("PASS" if outcome["passed"] else "FAIL", args.output)
        return int(not outcome["passed"])
    else:
        rows = trace_rows(args.directory)
        if args.id and not (args.start or args.until):
            result = next((row for row in rows if args.id == row.get("trace_id")), None)
            if result is None:
                parser.error("trace ID was not found")
        elif args.start and args.until and not args.id:
            result = trace_summary(rows, args.start, args.until)
        else:
            parser.error("provide --id or both --start and --until")
        print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
