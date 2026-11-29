"""Capture A02 build/scan or read-only cluster acceptance evidence."""

from __future__ import annotations

import argparse
import json
import secrets
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    "api": ("api/Dockerfile", "api"),
    "ui": ("ui/Dockerfile", "ui"),
    "indexer": ("indexer/Dockerfile", "."),
}


class Evidence:
    def __init__(self, output: Path) -> None:
        output.mkdir(parents=True, exist_ok=False)
        self.output = output
        self.steps: list[dict] = []

    def run(self, name: str, *command: str) -> int:
        with (self.output / f"{name}.out").open("xb") as stdout, (
            self.output / f"{name}.err"
        ).open("xb") as stderr:
            try:
                code = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                                      check=False, timeout=1800).returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                stderr.write(f"{type(exc).__name__}: {exc}\n".encode())
                code = 125
        self.steps.append({"name": name, "command": command, "exit_code": code})
        with (self.output / "steps.json").open("w", encoding="utf-8") as stream:
            json.dump(self.steps, stream, indent=2)
        return code


def summarize_scan(report: dict) -> dict:
    results = report["Results"] or []
    counts: dict[str, int] = {}
    fixable: dict[str, int] = {}
    for result in results:
        for finding in result.get("Vulnerabilities") or []:
            severity = str(finding.get("Severity") or "UNKNOWN").upper()
            counts[severity] = counts.get(severity, 0) + 1
            if finding.get("FixedVersion"):
                fixable[severity] = fixable.get(severity, 0) + 1
    return {"findings_by_severity": counts, "fixable_by_severity": fixable}


def build_scan(evidence: Evidence) -> int:
    if evidence.run("docker-engine", "docker", "info", "--format", "{{.ServerVersion}}"):
        return 2
    if evidence.run("trivy-version", "trivy", "--version"):
        return 2
    result = 0
    summaries = {}
    tag = f"a02-evidence-{secrets.token_hex(6)}"
    for service, (dockerfile, context) in IMAGES.items():
        image = f"rahbar-{service}:{tag}"
        if evidence.run(f"{service}-build", "docker", "build", "-f", dockerfile,
                        "-t", image, context):
            result = 1
            continue
        # Keep unfixed and lower-severity findings in the inventory.
        if evidence.run(f"{service}-inventory", "trivy", "image", "--format", "json", image):
            result = 1
        else:
            try:
                raw = (evidence.output / f"{service}-inventory.out").read_text(encoding="utf-8")
                summaries[image] = summarize_scan(json.loads(raw))
            except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
                summaries[image] = {"error": f"{type(exc).__name__}: {exc}"}
                result = 1
        if evidence.run(f"{service}-gate", "trivy", "image", "--severity", "HIGH,CRITICAL",
                        "--ignore-unfixed", "--exit-code", "1", "--format", "json", image):
            result = 1
    with (evidence.output / "scan-summary.json").open("x", encoding="utf-8") as stream:
        json.dump(summaries, stream, indent=2)
    return result


def observe_cluster(evidence: Evidence, context: str) -> int:
    command = ("kubectl", "--context", context, "-n", "rahbar", "--request-timeout=30s")
    if evidence.run("namespace", *command, "get", "namespace", "rahbar", "-o", "name"):
        return 2
    checks = {
        "workloads": ("get", "deploy,statefulset,pods,svc,ingress,job,cronjob", "-o", "wide"),
        "persistence": ("get", "pvc", "-o", "wide"),
        "endpoints": ("get", "endpointslice", "-l", "kubernetes.io/service-name=api"),
        "network": ("get", "networkpolicy", "-o", "wide"),
        "autoscaling": ("get", "hpa"),
        "usage": ("top", "pods", "--containers"),
        "events": ("get", "events", "--sort-by=.metadata.creationTimestamp"),
        "rollout": ("rollout", "status", "deployment/api", "--timeout=20s"),
        "revisions": ("rollout", "history", "deployment/api"),
        "indexer": ("logs", "job/indexer", "--all-containers"),
    }
    return int(any([evidence.run(label, *command, *args) for label, args in checks.items()]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("build-scan")
    cluster = commands.add_parser("cluster")
    cluster.add_argument("--context", required=True)
    args = parser.parse_args()
    evidence = Evidence(args.output)
    return (build_scan(evidence) if args.mode == "build-scan"
            else observe_cluster(evidence, args.context))


if __name__ == "__main__":
    raise SystemExit(main())

