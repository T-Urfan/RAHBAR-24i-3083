"""Verify two local Ollama models actually perform embedding and JSON generation."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import httpx

from eval.a03 import utc, write

MODELS = ("nomic-embed-text", "llama3.2:3b")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--keep-loaded", action="store_true")
    parser.add_argument("--num-ctx", default=4096, type=int)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("provide a fresh evidence filename")
    report: dict = {"timestamp": utc(), "endpoint": f"http://127.0.0.1:{args.port}",
                    "status": "FAIL"}
    keep_alive = "5m" if args.keep_loaded else 0
    try:
        with httpx.Client(base_url=report["endpoint"], timeout=150, trust_env=False) as client:
            response = client.get("/api/tags")
            response.raise_for_status()
            inventory = response.json()["models"]
            report["inventory"] = inventory
            names = {row["name"].removesuffix(":latest") for row in inventory}
            if not set(MODELS) <= names:
                raise ValueError("one of the required model tags is missing")
            started = time.perf_counter()
            response = client.post("/api/embed", json={
                "model": MODELS[0], "input": ["search_query: Where do I return borrowed cables?"],
                "truncate": False, "keep_alive": keep_alive,
            })
            response.raise_for_status()
            body = response.json()
            vectors = body["embeddings"]
            if len(vectors) != 1 or not vectors[0] or not all(
                    type(value) in (int, float) and math.isfinite(value) for value in vectors[0]):
                raise ValueError("embedding response does not contain one finite vector")
            report["embedding"] = {"model": body["model"], "dimension": len(vectors[0]),
                                   "seconds": time.perf_counter() - started,
                                   "prompt_eval_count": body.get("prompt_eval_count")}
            started = time.perf_counter()
            response = client.post("/api/chat", json={
                "model": MODELS[1], "stream": False, "keep_alive": keep_alive,
                "messages": [{"role": "user", "content": 'Reply with {"status":"READY"}.'}],
                "format": {"type": "object", "properties": {
                    "status": {"type": "string", "enum": ["READY"]}},
                    "required": ["status"], "additionalProperties": False},
                "options": {"temperature": 0, "seed": 3083, "num_ctx": args.num_ctx,
                            "num_predict": 32},
            })
            response.raise_for_status()
            body = response.json()
            parsed = json.loads(body["message"]["content"])
            report["generation"] = {"model": body["model"], "response": parsed,
                                    "seconds": time.perf_counter() - started,
                                    "tokens": body.get("eval_count")}
            if body.get("done") is not True or parsed != {"status": "READY"}:
                raise ValueError("generation did not return the requested JSON")
            if args.keep_loaded:
                active = client.get("/api/ps")
                active.raise_for_status()
                report["resident_models"] = active.json()["models"]
        report["status"] = "PASS"
    except (httpx.HTTPError, OSError, KeyError, ValueError, TypeError) as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    write(args.output, report)
    print(json.dumps(report, indent=2))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
