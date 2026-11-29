"""Print one exact saved A03 trace or its reconstructed prompt for terminal capture."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = (Path(__file__).resolve().parents[1] /
        "eval/results/a03-cluster-evaluation-20261128-192957/traces-post-review")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("full", "prompt", "prompt-system", "prompt-user"))
    parser.add_argument("trace_id")
    parser.add_argument("--part", type=int, default=1)
    parser.add_argument("--parts", type=int, default=1)
    args = parser.parse_args()
    row = None
    for path in sorted(ROOT.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item.get("trace_id") == args.trace_id:
                row = item
                break
        if row is not None:
            break
    if row is None:
        raise SystemExit("trace ID not found")
    if args.mode == "full":
        raw = json.dumps(row, ensure_ascii=True, separators=(",", ":"))
        if args.parts < 1 or not 1 <= args.part <= args.parts:
            raise SystemExit("part must belong to 1..parts")
        start = len(raw) * (args.part - 1) // args.parts
        end = len(raw) * args.part // args.parts
        print(f"Trace {args.trace_id} | exact JSON characters {start + 1}-{end} of {len(raw)}")
        print(raw[start:end])
    else:
        print("Trace ID:", row["trace_id"])
        print("Index:", row.get("collection"), "Embedding:", row.get("embed_model"))
        for attempt, call in enumerate(row.get("prompt_attempts") or [], 1):
            print("Prompt attempt", attempt, "model", call.get("model"))
            for message in call.get("messages") or []:
                if args.mode == "prompt" or args.mode == f"prompt-{message['role']}":
                    content = message["content"]
                    if args.parts > 1:
                        start = len(content) * (args.part - 1) // args.parts
                        end = len(content) * args.part // args.parts
                        print("\nROLE", message["role"],
                              f"characters {start + 1}-{end} of {len(content)}")
                        print(content[start:end])
                    else:
                        print("\nROLE", message["role"], "\n", content)


if __name__ == "__main__":
    main()
