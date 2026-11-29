"""Collect canonical A03 evidence over actual loopback HTTP with native Chroma."""

from __future__ import annotations

import argparse
import os
import socket
import threading
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import chromadb
import httpx
import uvicorn
from httpx import URL

from app.config import get_settings as get_api_settings
from app.logjson import configure_logging
from app.main import app
from app.providers.llm import get_provider
from app.retrieval.chroma import ChromaRetriever
from app.services.readiness import ReadinessChecker
from app.services.versioning import wants_older_version
from eval.a03 import compare, decide, evaluate, fingerprint, read, write
from indexer.pipeline.config import get_settings as get_indexer_settings
from indexer.pipeline.ragops import run, shadow

from .a03_windows_preflight import candidate_preflight

ROOT = Path(__file__).resolve().parents[1]
OLLAMA = "http://127.0.0.1:11434"
DATA = ROOT / "eval/a03-data"
POLICY = ROOT / "k8s/overlays/a03/policy.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--traces", type=Path, required=True)
    parser.add_argument("--golden", type=Path, default=ROOT / "eval/golden.jsonl")
    parser.add_argument("--batch", choices=("batch-a", "batch-b"), default="batch-a")
    parser.add_argument("--top-k", nargs="+", type=int, default=[5, 6, 1])
    parser.add_argument("--runs", type=int, choices=(1, 2), default=2)
    parser.add_argument("--seed", type=int, default=3083)
    parser.add_argument("--baseline-results", type=Path,
                        help="completed baseline reports for resuming with the original scratch index")
    parser.add_argument("--first-repeat", type=int, choices=(1, 2), default=1)
    parser.add_argument("--ollama", default=OLLAMA)
    parser.add_argument("--num-ctx", type=int, default=4096,
                        help="shared generation context for every configuration")
    args = parser.parse_args()
    url = URL(args.ollama)
    if url.scheme != "http" or url.host != "127.0.0.1" or url.path != "/" or url.query:
        parser.error("--ollama must be an HTTP endpoint on 127.0.0.1")
    ollama = str(url).rstrip("/")
    scratch, results, traces = [value.resolve() for value in
                                (args.scratch, args.results, args.traces)]
    if len({scratch, results, traces}) != 3 or any(
            not path.is_relative_to(ROOT) for path in (scratch, results, traces)):
        parser.error("scratch, results and traces must be distinct directories inside the repo")
    if results.exists() or traces.exists() or scratch.exists() != bool(args.baseline_results):
        parser.error("use new results and traces, and reuse scratch only with baseline results")
    if args.first_repeat + args.runs > 3:
        parser.error("the experiment supports two repeat numbers")
    if not args.baseline_results and args.first_repeat != 1:
        parser.error("starting at repeat 2 requires a completed baseline checkpoint")
    if len(set(args.top_k)) != len(args.top_k) or any(value < 1 for value in args.top_k):
        parser.error("each top-k must be a distinct positive integer")
    if args.num_ctx < 1024:
        parser.error("--num-ctx must be at least 1024")
    if not args.baseline_results:
        scratch.mkdir(parents=True)
    elif not (scratch / "chroma" / "chroma.sqlite3").is_file():
        parser.error("the baseline's native Chroma index is missing")
    results.mkdir(parents=True)
    trace_dir = str(traces)
    os.environ["RAGOPS_TRACE_DIR"] = trace_dir
    os.environ["RAGOPS_GENERATION_SEED"] = str(args.seed)
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    # Use a single persistent native client for the writer and the read-only API wrapper.
    db = chromadb.PersistentClient(path=str(scratch / "chroma"))
    writer = replace(get_indexer_settings(), ollama_url=ollama, collection="a03-windows")
    saved = {}
    if args.baseline_results:
        config = read(args.baseline_results / "configuration.json")
        if (config["batch"], config["seed"], config["generation_context"],
                config["golden_sha256"]) != (
                args.batch, args.seed, args.num_ctx, fingerprint(args.golden)):
            parser.error("batch, seed, generation context or golden set differs from baseline")
        baseline = config["baseline_collection"]
        candidate = config["candidate_collection"]
        baseline_k = config["top_k"][0]
        for repetition in range(args.first_repeat, args.first_repeat + args.runs):
            report = read(args.baseline_results / f"k{baseline_k}-repeat-{repetition}.json")
            if report["status"] not in {"PARTIAL", "COMPLETE"} or report["collection"] != baseline:
                parser.error("a measured baseline report is required for each requested repeat")
            saved[repetition] = report
        if baseline_k in args.top_k:
            parser.error("the saved baseline top k must not be repeated during resume")
        for name in (baseline, candidate):
            original = db.get_collection(name, embedding_function=None)
            if (original.metadata or {}).get("index_fingerprint") != report["index_fingerprint"]:
                parser.error("the original index fingerprint does not match the baseline checkpoint")
    else:
        ordered_batches = ("batch-a", "batch-b") if args.batch == "batch-b" else ("batch-a",)
        for batch in ordered_batches:
            published = run(DATA / f"{batch}.json", DATA / batch, scratch / "lake", writer,
                            client=db)
            write(results / f"ingestion-{batch}.json", published)
        baseline = published["collection"]
        candidate = shadow(baseline, scratch / "lake", replace(writer, collection="a03-shadow"), db)
        baseline_k = args.top_k[0]
    settings = replace(get_api_settings(), ollama_url=ollama, retriever="chroma",
                       llm_provider="ollama-host", embed_model=writer.embed_model,
                       llm_model="llama3.2:3b", cache_enabled=False, redis_host="",
                       temperature=.1, llm_num_ctx=args.num_ctx, llm_timeout_seconds=150)
    configure_logging(settings.log_level)

    def activate(k: int, collection: str) -> ChromaRetriever:
        options = replace(settings, top_k=k, pinned_collection=collection)
        retriever = ChromaRetriever(options, client_factory=lambda _: db)
        app.state.settings = options
        app.state.retriever = retriever
        app.state.provider = get_provider(options)
        app.state.cache = None
        app.state.readiness = ReadinessChecker(options, retriever, None)
        return retriever

    activate(baseline_k, baseline)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        endpoint = f"http://127.0.0.1:{port}"
        server = uvicorn.Server(uvicorn.Config(app, lifespan="off", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(.05)
            if not server.started:
                raise RuntimeError("local evaluation API did not start")
            with httpx.Client(timeout=160, trust_env=False) as client:
                response = client.get(f"{endpoint}/readyz")
                response.raise_for_status()
                write(results / "api-ready.json", response.json())
            write(results / "configuration.json", {
                "endpoint": endpoint, "batch": args.batch, "seed": args.seed,
                "top_k": args.top_k, "runs_per_top_k": args.runs,
                "baseline_top_k": baseline_k, "first_repeat": args.first_repeat,
                "baseline_results": str(args.baseline_results) if args.baseline_results else None,
                "baseline_collection": baseline, "candidate_collection": candidate,
                "golden_sha256": fingerprint(args.golden), "temperature": settings.temperature,
                "generation_context": settings.llm_num_ctx,
                "host": "Windows native Chroma and real Ollama"})
            run_reports = {baseline_k: list(saved.values())} if saved else {}
            for k in args.top_k:
                retriever = activate(k, baseline if k == baseline_k else candidate)

                def retrieve_noisy(question: str, active: ChromaRetriever = retriever) -> list[dict]:
                    return [passage.model_dump() for passage in active.retrieve(
                        question, k=active.settings.top_k,
                        include_superseded=wants_older_version(question))]

                measured = []
                for attempt in range(args.first_repeat, args.first_repeat + args.runs):
                    if k != baseline_k:
                        evidence = results / f"k{k}-repeat-{attempt}-preflight.jsonl"
                        if not candidate_preflight(evidence):
                            print(f"BLOCKED top-k {k} repeat {attempt}: memory preflight; "
                                  f"see {evidence}", flush=True)
                            return 75
                    file = results / f"k{k}-repeat-{attempt}.json"
                    print(f"START {datetime.now(timezone.utc).isoformat()} {file.name}", flush=True)
                    report = evaluate(argparse.Namespace(
                        api=endpoint, ollama=ollama, top_k=k, seed=args.seed,
                        golden=args.golden, pairs=DATA / "embedding-pairs.json",
                        traces=traces, embed_model=writer.embed_model, llm=settings.llm_model,
                        human_labels=None), file, noise_retriever=retrieve_noisy)
                    measured.append(report)
                    print(f"{report['status']} {file.name} {report.get('error', '')}", flush=True)
                run_reports[k] = measured
                if len(measured) == 2:
                    write(results / f"k{k}-repeat-delta.json", compare(*measured))
                if k != baseline_k:
                    for index, (base, added) in enumerate(
                            zip(run_reports[baseline_k], measured, strict=True), args.first_repeat):
                        write(results / f"k{k}-gate-repeat-{index}.json",
                              decide(base, added, read(POLICY)))
            return int(any(r["status"] == "BLOCKED"
                           for reports in run_reports.values() for r in reports))
        finally:
            server.should_exit = True
            thread.join(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
