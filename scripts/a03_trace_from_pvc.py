"""Find a live A03 trace by ID on the trace PVC and print release provenance."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_id")
    parser.add_argument("--root", type=Path, default=Path("/traces"))
    args = parser.parse_args()
    for path in sorted(args.root.rglob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("trace_id") != args.trace_id:
                continue
            for key in ("trace_id", "query", "collection", "index_version", "embed_model",
                        "embed_digest", "generation_model"):
                print(f"{key}: {row.get(key)}")
            print("answer:", row.get("response", {}).get("answer"))
            return
    raise SystemExit("trace ID not found")


if __name__ == "__main__":
    main()
