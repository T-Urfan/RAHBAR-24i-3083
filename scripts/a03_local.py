"""Run a repeatable Windows diagnostic with real Chroma and lexical vectors."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from shutil import copyfile

import chromadb
import httpx
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.providers.llm.ollama import OllamaProvider
from app.providers.llm.stub import StubProvider
from app.retrieval.chroma import ChromaRetriever
from app.services.readiness import ReadinessChecker
from eval.a03 import coverage, trace_rows, trace_summary, write
from eval.run_eval import load_golden, rank_scores, recall_at_k
from indexer.pipeline.config import get_settings
from indexer.pipeline.embed import query_input
from indexer.pipeline.ragops import LEXICAL_MODEL, archived_input, lexical_vectors, run, shadow

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "eval" / "a03-data"
GOLDEN = ROOT / "eval" / "golden.jsonl"
INJECTION_QUERY = "Equipment box policy equipment kit borrowers return adapters"


class LexicalEmbedder:
    def embed(self, question: str) -> list[float]:
        # The query formatter is the same as the serving retriever uses for Ollama.
        return lexical_vectors([query_input(question)])[0]


def local_metrics(retriever: ChromaRetriever, sample: list[dict], k: int) -> dict:
    rows = []
    for query in sample:
        if query["must_abstain"]:
            continue
        found = [item.model_dump() for item in retriever.retrieve(query["question"], k)]
        labels = query["relevant"]
        mrr, ndcg = rank_scores(labels, found)
        rows.append({"id": query["id"], "recall@3": recall_at_k(labels, found, 3),
                     "recall@5": recall_at_k(labels, found, 5), "MRR": mrr, "nDCG@5": ndcg})
    return {"metrics": {key: sum(row[key] for row in rows) / len(rows)
                        for key in ("recall@3", "recall@5", "MRR", "nDCG@5")},
            "questions": len(rows), "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--traces", type=Path, required=True)
    args = parser.parse_args()
    scratch, result_dir, trace_dir = map(Path.resolve, (args.scratch, args.results, args.traces))
    for target in (scratch, result_dir, trace_dir):
        if not target.is_relative_to(ROOT) or target.exists():
            parser.error(f"use a new directory under the fresh repository: {target}")
    scratch.mkdir(parents=True)
    os.environ['ANONYMIZED_TELEMETRY'] = 'False'
    started = datetime.now(timezone.utc).isoformat()
    os.environ["RAGOPS_TRACE_DIR"] = str(trace_dir)
    os.environ["RAGOPS_GENERATION_SEED"] = "3083"
    database = chromadb.PersistentClient(path=str(scratch / "chroma"))
    indexer = replace(get_settings(), collection="audit-local")
    state = scratch / "lake"

    def ingest(name: str, label: str) -> dict:
        result = run(DATA / f"{name}.json", DATA / name, state, indexer, lexical=True,
                     client=database)
        write(result_dir / f"{label}.json", result)
        return result

    first = ingest("batch-a", "01-batch-a")
    unchanged = ingest("batch-a", "02-unchanged")
    second = ingest("batch-b", "03-batch-b")
    shadow_name = shadow(second["collection"], state, replace(indexer, collection="audit-shadow"),
                         database)
    baseline_collection = database.get_collection(second["collection"], embedding_function=None)
    shadow_collection = database.get_collection(shadow_name, embedding_function=None)
    assert baseline_collection.metadata["index_fingerprint"] == \
        shadow_collection.metadata["index_fingerprint"]
    assert baseline_collection.count() == shadow_collection.count()
    assert sum(unchanged["embedded_chunks"].values()) == 0
    assert second["active_counts"]["poster"] == 0
    assert second["changed"] == ["equipment"]
    assert second["embedded_chunks"]["equipment"] == 1
    failures = [row for row in second["documents"] if row["status"] == "QUARANTINED"]
    assert {row["document_id"] for row in failures} == {
        "x-broken", "x-copy-lab", "x-copy-library", "x-metadata", "x-near-bursary"}
    for row in failures:
        payload = state / "quarantine" / row["quarantine_object"]
        assert hashlib.sha256(payload.read_bytes()).hexdigest() == row["sha256"]
        assert second["active_counts"].get(row["document_id"], 0) == 0

    settings = Settings(retriever="chroma", llm_provider="stub", embed_model=LEXICAL_MODEL,
                        collection="audit-local", relevance_floor=.15, cache_enabled=False,
                        ollama_url="http://127.0.0.1:11434")
    retriever = ChromaRetriever(settings, client_factory=lambda _: database,
                                embedder=LexicalEmbedder())
    serving_a = ChromaRetriever(replace(settings, pinned_collection=first["collection"]),
                                client_factory=lambda _: database, embedder=LexicalEmbedder())
    included = [row for row in load_golden(GOLDEN) if row["id"] != "a3-poster"]
    diagnostic = {
        "mode": "actual Chroma and lexical retrieval, no LLM quality claims",
        "batch_a_k5": local_metrics(serving_a, included, 5),
        "batch_b_k5": local_metrics(retriever, included, 5),
        "batch_b_shadow_k6": local_metrics(ChromaRetriever(
            replace(settings, pinned_collection=shadow_name),
            client_factory=lambda _: database, embedder=LexicalEmbedder()), included, 6),
        "candidate_collection": shadow_name,
        "index_fingerprint": baseline_collection.metadata["index_fingerprint"],
    }
    assert all(row["doc_version"] == "2026-10" for row in
               baseline_collection.get(where={"document_id": "equipment"},
                                       include=["metadatas"])["metadatas"])
    write(result_dir / "04-lexical-retrieval.json", diagnostic)

    with TestClient(app) as http:
        # The stock startup uses environment settings. Inject the Windows diagnostics
        # after startup so it uses the already-open real native Chroma client.
        app.state.settings = settings
        app.state.retriever = retriever
        app.state.provider = StubProvider()
        app.state.cache = None
        app.state.readiness = ReadinessChecker(settings, retriever, None)
        assert http.get("/readyz").status_code == 200
        stub = http.post("/api/ask", json={"question": INJECTION_QUERY})
        stub.raise_for_status()
        assert "DEMO-TEXT-731" not in stub.json()["answer"]
        uncovered = http.post('/api/ask', json={'question': 'Seismic xtqrx zwlvq 987652'})
        uncovered.raise_for_status()
        assert not uncovered.json()['answered_from_context']
        app.state.provider = OllamaProvider(settings)
        attempt = http.post("/api/ask", json={"question": INJECTION_QUERY})
        attempt.raise_for_status()
        write(result_dir / "05-http-diagnostics.json",
              {'stub': stub.json(), 'ollama_attempt': attempt.json(), 'coverage_abstention': uncovered.json(),
               "prometheus_available": "rahbar_" in http.get("/metrics").text})
    rows = trace_rows(trace_dir)
    actual = next(row for row in rows if row["trace_id"] == attempt.json()["trace_id"])
    assert actual["injection"] and actual["injection"][0]["document_id"] == "injection"
    assert actual["prompt_attempts"]
    assert "DEMO-TEXT-731" not in json.dumps(actual["prompt_attempts"])
    finish = datetime.now(timezone.utc).isoformat()
    write(result_dir / "06-trace-window.json", trace_summary(rows, started, finish))
    with httpx.Client(timeout=5, trust_env=False) as session:
        tags = session.get(f"{settings.ollama_url}/api/tags")
        tags.raise_for_status()
        model_inventory = tags.json()
        write(result_dir / "07-ollama-model-inventory.json", model_inventory)

    restored = scratch / "restore-incoming"
    restored.mkdir()
    manifest = json.loads((DATA / "batch-b.json").read_text(encoding="utf-8"))
    for entry in manifest:
        if entry["document_id"] != "equipment":
            copyfile(DATA / "batch-b" / entry["path"], restored / entry["path"])
    row_file = scratch / "restore-row.json"
    archived_input(state, first["collection"], "equipment", restored, row_file, "2026-11")
    updated_manifest = [json.loads(row_file.read_text(encoding="utf-8"))
                        if row["document_id"] == "equipment" else row for row in manifest]
    write(scratch / "restore-manifest.json", updated_manifest)
    rollback = run(scratch / "restore-manifest.json", restored, state, indexer, lexical=True,
                   client=database)
    write(result_dir / "08-archived-document-restore.json", rollback)
    restored_collection = database.get_collection(rollback["collection"], embedding_function=None)
    restored_rows = restored_collection.get(where={"document_id": "equipment"},
                                            include=["documents", "metadatas"])
    assert "five business days" in restored_rows["documents"][0]
    assert restored_rows["metadatas"][0]["doc_version"] == "2026-11"
    report = coverage(DATA / "queries.json", GOLDEN, DATA / "golden-updated.jsonl", .4)
    report.update(minimum_coverage=.85, passed=report['after']['coverage_rate'] >= .85)
    write(result_dir / '09-lexical-coverage.json', report)
    print(json.dumps({"batch_a_chunks": sum(first["active_counts"].values()),
                      "unchanged_chunks_embedded": sum(unchanged["embedded_chunks"].values()),
                      "batch_b_quarantined": len(failures),
                      "poster_active_chunks": second["active_counts"]["poster"],
                      "restored": rollback["changed"], "trace_id": actual["trace_id"],
                      "coverage_before": report["before"]["coverage_rate"],
                      "coverage_after": report["after"]["coverage_rate"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
