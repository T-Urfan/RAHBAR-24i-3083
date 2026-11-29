"""Start a gate-only A03 Kubernetes Job against saved reviewed reports."""

from __future__ import annotations

import argparse
import json
import subprocess


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--namespace", default="rahbar-handoff-a03")
    parser.add_argument("--replay-run", default="a03-final-review")
    args = parser.parse_args()
    command = ["kubectl", "-n", args.namespace]
    created = subprocess.run(command + ["create", "job", "--from=cronjob/ragops-eval",
                                        args.name, "--dry-run=client", "-o", "json"],
                             capture_output=True, text=True, check=True)
    job = json.loads(created.stdout)
    job["spec"]["backoffLimit"] = 0
    container = job["spec"]["template"]["spec"]["containers"][0]
    container["env"].extend([{"name": "EVAL_ACTION", "value": "gate"},
                             {"name": "REPLAY_RUN", "value": args.replay_run}])
    applied = subprocess.run(command + ["apply", "-f", "-"], input=json.dumps(job),
                             text=True, capture_output=True, check=True)
    print(applied.stdout.strip())


if __name__ == "__main__":
    main()
