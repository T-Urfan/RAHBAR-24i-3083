import json
from pathlib import Path

import yaml

from scripts.a02_acceptance import build_scan, observe_cluster, summarize_scan


class Capture:
    def __init__(self, output, failure: str = "") -> None:
        self.output = output
        self.failure = failure
        self.steps = {}

    def run(self, label, *command):
        self.steps[label] = command
        if label.endswith("-inventory"):
            (self.output / f"{label}.out").write_text(json.dumps({"Results": []}))
        return int(label == self.failure)


def test_missing_engine_prevents_builds(tmp_path):
    capture = Capture(tmp_path, "docker-engine")
    assert build_scan(capture) == 2
    assert list(capture.steps) == ["docker-engine"]


def test_build_failures_do_not_scan_stale_images(tmp_path):
    capture = Capture(tmp_path, "api-build")
    assert build_scan(capture) == 1
    assert "api-inventory" not in capture.steps
    assert capture.steps["indexer-build"][-1] == "."
    assert "--ignore-unfixed" in capture.steps["indexer-gate"]
    assert "--ignore-unfixed" not in capture.steps["indexer-inventory"]


def test_cluster_observations_keep_context_and_capture_after_failure(tmp_path):
    capture = Capture(tmp_path, "usage")
    assert observe_cluster(capture, "disposable") == 1
    assert "indexer" in capture.steps
    assert all(cmd[1:5] == ("--context", "disposable", "-n", "rahbar")
               for cmd in capture.steps.values())



def test_scan_summary_includes_unfixed_findings():
    assert summarize_scan({"Results": [{"Vulnerabilities": [
        {"Severity": "HIGH", "FixedVersion": "2"},
        {"Severity": "HIGH"},
        {"Severity": "LOW", "FixedVersion": "3"},
    ]}]}) == {
        "findings_by_severity": {"HIGH": 2, "LOW": 1},
        "fixable_by_severity": {"HIGH": 1, "LOW": 1},
    }


def test_repository_workflows_keep_release_dependencies():
    root = Path(__file__).resolve().parents[1] / ".github/workflows"
    ci, cd = [yaml.load((root / f"{name}.yml").read_text(encoding="utf-8"),
                        Loader=yaml.BaseLoader) for name in ("ci", "cd")]
    assert ci["on"]["pull_request"]["branches"] == ["main"]
    assert ci["on"]["push"]["branches"] == ["dev"]
    assert ci["jobs"]["scan"]["needs"] == ["build"]
    assert any("eval/run_eval.py" in step.get("run", "")
               for step in ci["jobs"]["e2e-eval"]["steps"])
    assert cd["on"]["push"]["branches"] == ["main"]
    assert "test" in cd["jobs"]["build-push"]["needs"]
    assert cd["jobs"]["deploy"]["needs"] == ["build-push"]
    tags = [step["with"]["tags"] for step in cd["jobs"]["build-push"]["steps"]
            if "tags" in step.get("with", {})]
    assert len(tags) == 3 and all(tag.endswith("${{ github.sha }}") for tag in tags)
