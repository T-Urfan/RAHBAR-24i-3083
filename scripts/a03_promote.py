"""Validate a reviewed A03 decision before an explicit Kubernetes promotion."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from eval.a03 import fingerprint, read


def kubectl(context: str, *args: str) -> str:
    return subprocess.run(["kubectl", "--context", context, "--namespace", "rahbar", *args],
                          check=True, text=True, stdout=subprocess.PIPE).stdout


def deployment(context: str, name: str) -> tuple[dict, int]:
    parsed = json.loads(kubectl(context, "get", "deployment", name, "-o", "json"))
    spec = parsed["spec"]["template"]["spec"]
    return next(item for item in spec["containers"] if item["name"] == "api"), parsed["metadata"][
        "generation"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--decision", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    decision = read(args.decision)
    if (decision.get("passed") is not True or not decision.get("reviewed_run")
            or decision.get("policy_sha256") != fingerprint(args.policy)
            or len(decision.get("repeats", [])) != 2
            or any(repeat.get("passed") is not True for repeat in decision["repeats"])):
        parser.error("a passing two-run reviewed decision under this policy is required")
    names = [decision.get("baseline_collection"), decision.get("collection")]
    if any(not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]{2,62}", name) for name in names) or names[0] == names[1]:
        parser.error("a separate evaluated baseline and candidate collection are required")
    ks = [item["top_k"] for item in (decision["baseline_configuration"],
                                    decision["candidate_configuration"])]
    live_policy = kubectl(args.context, "get", "configmap", "ragops-policy",
                          "-o", "jsonpath={.data.policy\\.json}")
    if json.loads(live_policy) != read(args.policy):
        parser.error("cluster release policy differs from the reviewed policy")
    live, before = deployment(args.context, "api")
    candidate, _ = deployment(args.context, "api-candidate")
    if live["image"] != candidate["image"]:
        parser.error("both deployments must run the same built API image for a top-k experiment")
    for live_spec, expected, expected_k in ((live, names[0], ks[0]),
                                           (candidate, names[1], ks[1])):
        env = {item["name"]: item.get("value") for item in live_spec.get("env", [])}
        if env.get("CHROMA_PINNED_COLLECTION") != expected or env.get("TOP_K") != str(expected_k):
            parser.error("pin both deployments to the evaluated collections and top-k values")
    change = {"spec": {"template": {"spec": {"containers": [{"name": "api", "env": [
        {"name": "CHROMA_PINNED_COLLECTION", "value": names[1]},
        {"name": "TOP_K", "value": str(ks[1])}]}]}}}}
    if not args.apply:
        print(json.dumps(change, indent=2))
        return 0
    # Guard against edits to the live Deployment between the read and the patch.
    body = json.loads(kubectl(args.context, "get", "deployment", "api", "-o", "json"))
    if body["metadata"]["generation"] != before:
        parser.error("live Deployment changed since verification")
    change["metadata"] = {"resourceVersion": body["metadata"]["resourceVersion"]}
    print(kubectl(args.context, "patch", "deployment", "api", "--type=strategic",
                  "-p", json.dumps(change, separators=(",", ":"))))
    print(kubectl(args.context, "rollout", "status", "deployment/api", "--timeout=300s"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
