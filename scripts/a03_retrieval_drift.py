"""Compare Nomic-backed retrieval on two published Batch A/B collections."""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import chromadb

from app.config import Settings
from app.retrieval.chroma import ChromaRetriever
from eval.a03 import write
from eval.run_eval import load_golden

from .a03_local import local_metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chroma", type=Path, required=True)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() or not (args.chroma / "chroma.sqlite3").is_file():
        parser.error("existing Chroma database and fresh evidence filename required")
    db = chromadb.PersistentClient(path=str(args.chroma))
    settings = Settings(retriever="chroma", embed_model="nomic-embed-text",
                        ollama_url="http://127.0.0.1:11435")
    first = load_golden(Path("eval/golden.jsonl"))
    second = {row["id"]: row for row in load_golden(Path("eval/a03-data/batch-b-questions.jsonl"))}
    matched = [row for row in first if not row["must_abstain"] and row["id"] in second
               and all(row[key] == second[row["id"]][key] for key in ("question", "relevant"))]
    if not matched:
        parser.error("no matched answerable questions")
    stages: dict[str, dict] = {}
    report = {"mode": "real Nomic native-Chroma retrieval only", "top_k": 5,
              "sample_ids": [row["id"] for row in matched], "stages": stages}
    for stage, collection in (("before", args.before), ("after", args.after)):
        retriever = ChromaRetriever(replace(settings, pinned_collection=collection),
                                    client_factory=lambda _: db)
        status = retriever.describe()
        if status.active != collection or status.embed_model != settings.embed_model:
            raise RuntimeError(f"unexpected embedding pin or collection for {stage}: {status}")
        stages[stage] = {"collection": collection, **local_metrics(retriever, matched, 5)}
    write(args.out, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

