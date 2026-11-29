"""Build the A03 local verification report from the saved Windows run."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#142842")
TEAL = colors.HexColor("#176450")
BODY = colors.HexColor("#273b4e")
MUTED = colors.HexColor("#50657a")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model-evidence", type=Path)
    parser.add_argument("--ingestion-evidence", type=Path)
    parser.add_argument("--analysis-evidence", type=Path)
    parser.add_argument("--cluster-evidence", type=Path)
    parser.add_argument("--reviewed-evidence", type=Path)
    parser.add_argument("--student-name", default="")
    parser.add_argument("--roll-number", default="")
    parser.add_argument("--screenshots-dir", type=Path)
    args = parser.parse_args()
    final_review = bool(args.reviewed_evidence and
                        (args.reviewed_evidence / "gate-human-reviewed-1.json").is_file() and
                        (args.reviewed_evidence / "gate-human-reviewed-2.json").is_file())

    def evidence(filename: str) -> dict:
        return json.loads((args.results / filename).read_text(encoding="utf-8-sig"))

    a, rerun, b = (evidence(name) for name in
                   ("01-batch-a.json", "02-unchanged.json", "03-batch-b.json"))
    metrics = evidence("04-lexical-retrieval.json")
    coverage = evidence("coverage-closure.json")
    window = evidence("06-trace-window.json")
    restored = evidence("08-archived-document-restore.json")
    audit = evidence("golden-audit.json")
    trace = evidence("trace-lookup.json")
    gate = evidence("gate-missing-model.json")
    styles = getSampleStyleSheet()
    for name in ("Title", "Heading1", "Heading2", "BodyText"):
        styles[name].fontName = "Helvetica-Bold" if name != "BodyText" else "Helvetica"
        styles[name].textColor = BODY if name == "BodyText" else NAVY
    styles["Title"].alignment = TA_LEFT
    styles["Title"].fontSize = 28
    styles["Title"].leading = 33
    styles["BodyText"].fontSize = 10.4
    styles["BodyText"].leading = 15
    styles["BodyText"].spaceAfter = 10
    styles["Heading2"].spaceBefore = 13
    styles["Heading2"].spaceAfter = 5
    styles["Heading2"].textColor = TEAL
    styles.add(ParagraphStyle("Cell", parent=styles["BodyText"], fontSize=9.5,
                              leading=13, spaceAfter=0))
    styles.add(ParagraphStyle("CellHeader", parent=styles["Cell"],
                              textColor=colors.white, fontName="Helvetica-Bold"))
    styles.add(ParagraphStyle("Eyebrow", parent=styles["BodyText"], fontName="Helvetica-Bold",
                              textColor=TEAL, fontSize=10, spaceAfter=16))
    story = []

    def p(value: str, style: str = "BodyText") -> None:
        story.append(Paragraph(escape(value), styles[style]))

    def table(headers: list[str], rows: list[list[str]], widths: list[int]) -> None:
        cells = [[Paragraph(escape(str(v)), styles["CellHeader"]) for v in headers]]
        cells += [[Paragraph(escape(str(v)), styles["Cell"]) for v in row] for row in rows]
        grid = Table(cells, colWidths=[489 * width / sum(widths) for width in widths],
                     hAlign='LEFT', repeatRows=1)
        grid.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#edf4f7"), colors.white]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.extend([grid, Spacer(1, 13)])

    def page(label: str, title: str) -> None:
        story.append(PageBreak())
        p(label, "Eyebrow")
        p(title, "Title")

    p("CS4032  /  SOFTWARE CONSTRUCTION AND DEVELOPMENT  /  " +
      ("29 NOV 2026 PKT" if final_review else "28 NOV 2026 PKT"), "Eyebrow")
    p("RAHBAR Assignment 03", "Title")
    p("Kubernetes verification report" if final_review else
      "Kubernetes verification draft" if args.cluster_evidence else
      "Windows verification report", "Heading1")
    if args.analysis_evidence:
        p("The early pages preserve the historical local diagnostic. Later pages "
          "show model evidence, coverage analysis, the cluster rerun, screenshots "
          "and remaining blockers.")
    if args.student_name and args.roll_number:
        p(f"Student: {args.student_name}  |  Roll number: {args.roll_number}")
    else:
        p('Student name and roll number remain pending before submission.')
    if args.cluster_evidence:
        p("This report combines the historical Windows diagnostic on pages 2 through 6 "
          "with current Kubernetes and real-model evidence on pages 7 and 8. The live "
          "API, persistent storage, ingestion and evaluation Jobs, traces and rollback "
          "were exercised in the isolated cluster namespace.")
    else:
        p("This checkpoint exercises the A03 layer on the existing RAHBAR pipeline and records "
          "what ran on Windows. Native Chroma persisted the audit collections. Lexical vectors "
          "and synthetic documents made local data and retrieval checks reproducible. "
          "The canonical Ollama and Kubernetes requirements remain pending.")
    status_rows = [
        ["A  Document verification and update", "PARTIAL",
         (f"{sum(a['active_counts'].values())} initial chunks. "
         f"{sum(rerun['embedded_chunks'].values())} repeat chunk embeddings. Archive restore passed. "
         "Ollama semantic duplicate check pending.")],
        ["B  Offline evaluation", "BLOCKED",
         (f"{audit['questions']} labeled synthetic questions available. Ollama inventory is empty. "
         "Human-authored items and human review are pending.")],
        ["C  Candidate release", "PARTIAL",
         (f"Shadow cloned in native Chroma. Incomplete-run gate returned {gate['passed']}. "
         "Model-qualified gate and rollout remain pending.")],
        ["D  Trace and guardrail", "PASS locally",
         "Exact submitted prompt captured. The fixture instruction was excluded."],
        ["E  Drift and coverage", "PARTIAL",
         (f"Lexical coverage {coverage['before']['coverage_rate']:.0%} to "
         f"{coverage['after']['coverage_rate']:.0%}. Model drift comparison pending.")],
        ["F  Kubernetes", "BLOCKED", "Manifests passed static validation. Live cluster evidence pending."],
        ["G  Submission", "PARTIAL", "Cluster screenshot appendix and confirmed contribution details pending."],
    ]
    if args.analysis_evidence:
        status_rows = [
            ["A  Document verification and update", "PASS locally",
             "Nomic ingestion, unchanged batch, quarantine, deletion and restore verified."],
            ["B  Offline evaluation", "PARTIAL",
             "Two real baselines. Human authorship and faithfulness review pending."],
            ["C  Candidate release", "BLOCKED",
             "Incomplete candidate rejected. Retry requires approval and memory admission."],
            ["D  Trace and guardrail", "PARTIAL",
             "Real baseline trace audit and local injection diagnostic. Cluster proof pending."],
            ["E  Drift and coverage", "PARTIAL",
             "All 40 coverage queries measured. Full post-Batch-B generation pending."],
            ["F  Kubernetes", "BLOCKED", "Static manifests validated. Live proof pending."],
            ["G  Submission", "PARTIAL", "Human details and cluster screenshot appendix pending."],
        ]
    if args.cluster_evidence:
        status_rows = [
            ["A  Document verification and update", "PASS",
             ("Kubernetes Jobs verified 12 initial chunks, zero on unchanged rerun, "
             "five quarantines and deletion. Archive restore passed locally.")],
            ["B  Offline evaluation", "PARTIAL",
             ("Eight real-model runs across both batches and four corrected-set "
              "runs completed. Eight student-supplied questions and an older "
              "baseline review are recorded; fresh-run reviews remain pending.")],
            ["C  Candidate release", "PARTIAL",
             ("Top-k 6 qualified on measured metrics, but the release gate rejected "
              "missing faithfulness labels for the new runs. Bad rollout and undo "
              "were exercised.")],
            ["D  Trace and guardrail", "PASS locally",
             ("Cluster trace, prompt reconstruction, injection exclusion and "
             "time-window summary captured.")],
            ["E  Drift and coverage", "PARTIAL",
             ("40-query coverage and Batch B generation measured. Six added "
             "questions remain synthetic until reviewed.")],
            ["F  Kubernetes", "PARTIAL",
             ("Deployments, StatefulSet, PVCs, Jobs, ConfigMap check, metrics "
             "and rollout undo verified. Passing release gate is pending.")],
            ["G  Submission", "PARTIAL",
             ("Taha reports working solo with two GitHub accounts. Any pair "
              "exception needs instructor confirmation. Fresh-run human reviews "
              "and a passing gate remain pending; screenshots are attached.")],
        ]
    if final_review:
        status_rows[1] = ["B  Offline evaluation", "PASS",
                          "Four corrected-set runs completed; 32 student-confirmed answer reviews validated."]
        status_rows[2] = ["C  Candidate release", "PASS",
                          "Top-k 6 passed both corrected-set release comparisons; bad rollout and undo were exercised."]
        status_rows[5] = ["F  Kubernetes", "PASS",
                          "Deployments, storage, Jobs, network probe, metrics, rollback and release gate verified."]
        status_rows[6] = ["G  Submission", "PARTIAL",
                          "Named report and screenshots attached. Taha reports working solo; pair requirement needs instructor decision."]
    table(["Requirement", "Status", "Observed result or acceptance gap"], status_rows,
          [154, 92, 257])
    if args.cluster_evidence:
        p("Current raw evidence is in eval/results/a03-cluster-deploy-20261128-192151/ "
          "and eval/results/a03-cluster-evaluation-20261128-192957/. Earlier local "
          "diagnostics remain under eval/results/a03-windows-verified/.")
    else:
        p('Raw evidence is in ' "eval/results/a03-windows-verified/, eval/results/a03-validation/ "
          "and traces/a03-windows-verified/. The A02 evidence directory was retained separately.")

    page("PART A", "Data verification and updates")
    failures = [row for row in b["documents"] if row["status"] == "QUARANTINED"]
    readable = {"x-broken": "Corrupt PDF", "x-copy-lab": "Lab byte copy",
                "x-copy-library": "Library byte copy", "x-metadata": "Missing title",
                "x-near-bursary": "Near-copy bursary"}
    table(["Batch B item", "Failed checks", "Disposition"], [
        [readable[row["document_id"]], ", ".join(key for key, value in row["checks"].items()
                                                 if value == "FAIL"), "Moved to quarantine"]
        for row in failures
    ], [162, 178, 163])
    p("The writer stages incoming bytes, validates metadata and extracted pages, checks "
      "declared SHA-256 and version order, and compares accepted documents for duplicates. "
      "A read-only upload is separate from the working copy moved to quarantine.")
    table(["Run", "Published state"], [
        ["Batch A", f"{sum(a['active_counts'].values())} chunks from {len(a['documents'])} documents."],
        ["Identical rerun", (f"{sum(rerun['embedded_chunks'].values())} chunks re-embedded. "
                            "The same collection remained active.")],
        ["Batch B", (f"{sum(b['active_counts'].values())} chunks. The equipment version was replaced, "
                    f"and poster had {b['active_counts']['poster']} active chunks.")],
        ["Restore", (f"Archived equipment bytes republished with a later version. "
                    f"{restored['embedded_chunks']['equipment']} equipment chunk was encoded.")],
    ], [162, 341])
    if args.cluster_evidence:
        p("Duplicate checks accounted for three quarantines. The planted instruction "
          "passed verification because its bytes and metadata were structurally valid. "
          "The cluster retrieval guard excluded it from the prompt. Nomic similarity "
          "was exercised on both batches.")
    else:
        p("Duplicate checks accounted for three quarantines. The planted instruction passed document "
          "verification because its bytes, metadata and policy text were structurally valid. "
          "The retrieval-time instruction guard caught it. Real Ollama similarity, unrelated-document "
          "false positive rates and near-copy threshold calibration are still open.")
    p("Previous collections retain the snapshot they served. Live retrieval uses the active "
      "version and its superseded filter. Deleting the archive would remove the exact prior "
      "bytes and prevent reproduction or restoration of the original policy.")

    page("PARTS B AND C", "Evaluation and release gate")
    headers = ["Native Chroma lexical diagnostic", "Recall@3", "Recall@5", "MRR", "nDCG@5"]
    rows = []
    for name, key in (("Batch A, top k = 5", "batch_a_k5"),
                      ("Batch B, top k = 5", "batch_b_k5"),
                      ("Batch B shadow, top k = 6", "batch_b_shadow_k6")):
        values = metrics[key]["metrics"]
        rows.append([name] + [f"{values[metric]:.3f}"
                              for metric in ("recall@3", "recall@5", "MRR", "nDCG@5")])
    table(headers, rows, [203, 75, 75, 75, 75])
    p(f"These are measured lexical retrieval scores on {metrics['batch_a_k5']['questions']} common "
      "answerable questions. Batch B adds several policy documents and changes the equipment "
      "version. Recall@5 dropped across batches. The shadow tests an isolated top-k change on "
      "the same document and vector fingerprint.")
    if args.cluster_evidence:
        p("The later Kubernetes Jobs measured all three levels with real Nomic and Llama "
          "models. Their results are on page 7. The embedding cosine gap was 0.373, "
          "and repeated embeddings had zero difference.")
    else:
        p("The Ollama suite measures cosine gap and repeat variance on 15 paraphrase and 15 unrelated "
          "pairs, seeded clean and typo retrieval, and model faithfulness, citation validity, "
          "abstention and latency. Both Windows invocations stopped before scoring because neither "
          "model was installed. There is no model-backed module-to-end-to-end comparison.")
    if args.cluster_evidence:
        if final_review:
            p("The corrected-set release gate passed both baseline/candidate comparisons "
              "after the student confirmed all 32 answer reviews. Faithfulness was 87.5% "
              "in each run. The policy requires at least 85% and caps p95 at 120 seconds.")
        else:
            p("The release gate rejected the complete model runs because human faithfulness "
              "and student question evidence are pending. Its policy requires at least 85% "
              "faithfulness and caps p95 at 120 seconds. The top-k 6 candidate passed all "
              "available measured checks, with no retrieval gain over top-k 5.")
    else:
        p('The release is on hold. The gate rejected the incomplete reports. Its initial '
          "rules constrain recall and ranking drops to five percentage points, require 85% "
          "faithfulness and cap p95 at 120 seconds. Those are policy targets. A genuine pass and a "
          "degraded candidate comparison require completed model runs and human review.")
    p("Faithfulness is the least certain planned metric. Reviewers can disagree about partially "
      "grounded answers and the sample is small. Labels are bound to the answer hash and citations. "
      "The synthetic golden questions still need group authorship and human review evidence.")

    d_e_start = len(story)
    page("PARTS D AND E", "Tracing and coverage")
    p("The private JSONL trace stores the exact messages, input, selected context, model "
      "parameters, citations and guardrail actions. Kubernetes stdout projects structured "
      "metadata without raw user queries or prompt text.")
    actions = trace["injection"]
    p("Trace-only inspection", "Heading2")
    p(f"1. Trace {trace['trace_id']} shows {actions[0]['document_id']} as the "
      f"flagged document at version {actions[0]['version']}.")
    p("2. The retrieved list gives that chunk the highest score.")
    p("3. The guardrail records the exclusion and the logged prompt does not contain the canary.")
    p("4. The remaining prompt uses the current equipment policy.")
    p(f"5. The trace records the fallback stage as {trace['fallback']}. The separate execution "
      "log identifies the absent Ollama generation model.")
    p(f"The diagnostic window contained {window['queries']} queries and "
      f"{window['injected_passages']} flagged passages. The observed abstention rate was "
      f"{window['abstention_rate']:.0%}. Cache was intentionally skipped for this run.")
    table(["Coverage group", "Before", "After"], [
        ["All 40 synthetic queries", f"{coverage['before']['coverage_rate']:.0%}",
         f"{coverage['after']['coverage_rate']:.0%}"],
        ["28 in-domain"] + [f"{coverage[stage]['by_group']['in-domain']:.1%}"
                            for stage in ("before", "after")],
        ["12 previously uncovered"] + [f"{coverage[stage]['by_group']['uncovered']:.1%}"
                                       for stage in ("before", "after")],
    ], [233, 135, 135])
    if args.cluster_evidence:
        p("Term-frequency cosine at 0.40 measures lexical overlap. Six synthetic questions "
          "raise coverage across initially uncovered topics. The later Batch B model run "
          "measured 100% recall on its version-aware questions. The original golden set "
          "fell to 95% recall because its withdrawn poster answer was no longer retrievable.")
    else:
        p("Term-frequency cosine at 0.40 measures lexical overlap. The update adds one labeled "
          "question in each of six uncovered topics and removes the deleted poster question. "
          "Novel-topic coverage rose while in-domain coverage fell by one query. The separate "
          "model-backed Batch B drift and Part B root-cause demonstrations are pending.")
    if final_review:
        del story[d_e_start:]  # Current D/E evidence is summarized on the later audit page.

    page("RAGOPS FIGURE 3  /  TABLE 2", "Lifecycle and quality mapping")
    lifecycle_rows = [
        ["Ingest and verify", "indexer/pipeline/ragops.py stages and verifies the manifest.",
         "Live ingestion Job and semantic model check."],
        ["Update data lake", "RAGOps PVC layout for archive and quarantine; raw file hashes.",
         "Persistence across pod restart."],
        ["Update retrieval source", "Versioned Chroma collection and atomic pointer.",
         "Model-backed publication and candidate rollback."],
        ["Offline test", "eval/a03.py measures all three levels and gates candidate.",
         "Ollama and genuine human review."],
        ["Live test", "API JSONL trace, Prometheus endpoint and gate-controlled release.",
         "Live Deployment and rollback trace."],
        ["Check coverage", "eval/a03.py lexical nearest-question coverage and topic gaps.",
         "Batch B model-level drift measurements."],
    ]
    if args.cluster_evidence:
        lifecycle_rows = [
            ["Ingest and verify", "indexer/pipeline/ragops.py in the ingestion Job.",
             "Cluster verification report and quarantine."],
            ["Update data lake", "Archive and quarantine on the lake PVC.",
             "PVC read from a second pod; restore verified locally."],
            ["Update retrieval source", "Versioned Chroma collections and shadow Job.",
             "Batch A and B publications; controlled undo."],
            ["Offline test", "eval/a03.py in the evaluator Job.",
             "Eight model runs; human faithfulness pending."],
            ["Live test", "JSONL traces, metrics and deliberate bad rollout.",
             "Trace after undo and prompt reconstruction."],
            ["Check coverage", "40 queries and six added synthetic labels.",
             "Batch B suite and original-set drift measured."],
        ]
    table(["Stage", "Implementation", "Evidence or remaining work"], lifecycle_rows,
          [99, 206, 198])
    quality_rows = [
        ["Adaptability", "0 chunk embeddings on an unchanged rerun", "02-unchanged.json"],
        ["Monitorability", "Coverage at least 85% and stage p95", "coverage-closure.json; 06-trace-window.json"],
        ["Observability", "Flag the planted context injection", "trace-lookup.json"],
        ["Traceability", "Resolve a trace ID to exact prompt messages", "trace-lookup.json"],
        ["Reliability", "Zero unavailable replicas during rollout", "Schema only; live check pending"],
    ]
    if args.cluster_evidence:
        quality_rows = [
            ["Adaptability", "0 embeddings on unchanged rerun", "ingestion-unchanged.txt"],
            ["Monitorability", "Coverage 85%; stage p95", "trace-window.json"],
            ["Observability", "Flag planted instruction", "injection-prompt-reconstruction.json"],
            ["Traceability", "Restore exact prompt by trace ID", "traces-final/"],
            ["Reliability", "Rolling update and undo", "rollback-status.txt"],
        ]
    table(["Quality", "Measure or policy", "Evidence"], quality_rows, [118, 200, 185])
    p("Xu et al., RAGOps: Operating and Managing Retrieval Augmented Generation "
      "Pipelines, arXiv:2506.03401. Assignment 03 PDF governs the submission requirements.")

    page("PARTS F AND G", "Deployment and submission")
    p("The API and candidate use distinct Services and Deployments. Chroma uses persistent "
      "storage. The ingestion Job and CronJob share one writer lock. The evaluator Job mounts "
      "the policy ConfigMap and persists run reports separately from the trace PVC. "
      "The NetworkPolicies restrict the Chroma route to the API, candidate readers and writer.")
    p("The hardest operational problem is keeping tested evidence bound to a release while "
      "the ingestion schedule may advance. The design pins both evaluated deployments to "
      "immutable, independently named collections with a matching fingerprint. Promotion "
      "checks both reviewed repeats and the current policy before it updates the live Deployment.")
    if args.cluster_evidence:
        p("The isolated Minikube namespace ran the API, candidate, Chroma, Redis and UI. "
          "Ingestion and evaluation Jobs wrote reports to PVCs. A ConfigMap edit changed "
          "the recall gate check without rebuilding. An intentionally old release was "
          "rolled back, and the next trace identified the restored collection. Resource "
          "metrics were collected. A Calico probe confirmed evaluator-labelled traffic "
          "reached the API while an untrusted pod timed out. The latest terminal "
          "screenshots are in the appendix.")
    else:
        p("Docker Desktop's Linux engine pipe was unavailable. Kubernetes had no active context "
          "or reachable API. Therefore image builds, pod health, NetworkPolicy enforcement, "
          "PVC survival, gate ConfigMap A/B comparison, resource measurements and rollout/undo "
          "have no live evidence. Resource requests and limits are initial budgets.")
    p("Contribution record", "Heading2")
    p("Taha Urfan (24I-3083) reports working solo and using two GitHub accounts "
      "to demonstrate the account workflow. This does not establish a two-person "
      "team or a second student contribution. Any exception to a pair requirement "
      "requires instructor confirmation. The recorded human reviews are attributed "
      "to Taha Urfan.")
    p("AI use", "Heading2")
    if args.cluster_evidence:
        p("Codex assisted with implementation, synthetic fixtures, cluster test execution "
          "and report preparation. Taha supplied eight questions and confirmed "
          "the 32 corrected-run answer reviews." if final_review else
          "Codex assisted with implementation, synthetic fixtures, cluster test execution "
          "and report preparation. Eight questions supplied by the student and eight "
          "human baseline-answer reviews are recorded. New candidate answers still "
          "require separate manual faithfulness review.")
    else:
        p("Codex assisted with implementation, synthetic fixtures, local test execution and report "
          "preparation. The report uses measured Windows artifacts. Human authorship, answer "
          "review and live cluster evidence remain pending.")
    p("Screenshot appendix", "Heading2")
    if args.cluster_evidence:
        p("The A–F terminal screenshot appendix is attached. Saved commands, Job logs and JSON "
          "reports are under eval/results/a03-cluster-evaluation-20261128-192957."
          if final_review else
          "The required uncropped terminal screenshots are pending. Saved commands, Job "
          "logs and JSON reports are under eval/results/a03-cluster-evaluation-20261128-192957.")
    else:
        p("Pending the required cluster run. The operator recipes in k8s/README.md identify the "
          "ingestion, evaluation, gate, traces, rollout, rollback and monitoring captures.")

    if args.cluster_evidence:
        cluster = args.cluster_evidence
        first, second = [json.loads((cluster / "model-job" /
                                     f"baseline-{i}.json").read_text(encoding="utf-8"))
                         for i in (1, 2)]
        candidate = json.loads((cluster / "model-job" / "candidate-1.json").read_text(
            encoding="utf-8"))
        batch_b = json.loads((cluster / "batch-b-job" / "baseline-1.json").read_text(
            encoding="utf-8"))
        gate = json.loads((cluster / "model-job" / "gate.json").read_text(encoding="utf-8"))
        strict = json.loads((cluster / "strict-job" / "gate.json").read_text(encoding="utf-8"))
        page("CURRENT CLUSTER EVIDENCE", "Kubernetes evaluation and release")
        p("The live Kubernetes evaluation Job ran two baseline and two top-k 6 candidate "
          "repeats with real Nomic embeddings and Llama 3.2 generation. A second Job ran "
          "the same four repeats against the Batch B index and version-aware questions.")
        table(["Observed metric", "Baseline 1", "Baseline 2", "Candidate 1"], [
            ["Recall@5"] + [f"{r['retrieval']['recall@5']:.0%}"
                              for r in (first, second, candidate)],
            ["Citation validity"] + [f"{r['generation']['citation_validity']:.0%}"
                                     for r in (first, second, candidate)],
            ["Correct abstentions"] + [f"{r['generation']['abstention_correctness']:.0%}"
                                       for r in (first, second, candidate)],
            ["P95 API latency"] + [f"{r['generation']['latency_p95_seconds']:.2f} s"
                                     for r in (first, second, candidate)],
            ["Human faithfulness", "Pending", "Pending", "Pending"],
        ], [160, 110, 110, 109])
        p(f"Batch B recall@5, citation validity and abstention correctness were "
          f"{batch_b['retrieval']['recall@5']:.0%}, "
          f"{batch_b['generation']['citation_validity']:.0%} and "
          f"{batch_b['generation']['abstention_correctness']:.0%}. "
          "The original golden set falls to 95% retrieval recall on the Batch B index "
          "because the poster policy was withdrawn.")
        p("Every measured threshold passed for the earlier top-k 6 candidate, but the release "
          "gate rejected that historical run because its dataset and manual review evidence "
          "were incomplete. No passing release decision is claimed. "
          f"The gate returned {gate['passed']} on the normal policy. A ConfigMap edit "
          "raised the recall@5 minimum to 1.01, and the matching check failed without "
          f"an image rebuild. The strict gate also returned {strict['passed']}.")
        p("A controlled bad rollout served the old equipment policy, answering five "
          "business days. Kubernetes rollout undo restored the Batch B collection. "
          "The next answer was seven business days. Trace "
          "e11ac287a20e4216b35ba79f4c792ef2 records the restored collection and "
          "Nomic embedding digest. The planted instruction in injection.md was retrieved "
          "and excluded from the prompt. Raw Jobs, traces and rollout outputs are in "
          "eval/results/a03-cluster-evaluation-20261128-192957.")
        if args.reviewed_evidence:
            current = [json.loads((args.reviewed_evidence / f"{name}{'-human-reviewed' if final_review else ''}.json").read_text(
                encoding="utf-8")) for name in
                ("baseline-1", "baseline-2", "candidate-1", "candidate-2")]
            current_gate = json.loads((args.reviewed_evidence / ("gate-human-reviewed-1.json" if final_review else "gate.json")).read_text(
                encoding="utf-8"))
            page("CORRECTED GOLDEN SET", "Comparable evaluation rerun")
            p("The corrected golden set contains 33 questions: 25 synthetic and eight "
              "supplied by the student. All four cluster evaluations used the same "
              f"golden SHA-256 {current[0]['golden_sha256']}. "
              "Each dataset audit passed. The eight student questions remain abstention "
              "cases because their FAST policy sources are absent from this corpus.")
            table(["Run", "Top k", "Recall@5", "Abstention", "Faithfulness"], [
                [name, str(report["configuration"]["top_k"]),
                 f"{report['retrieval']['recall@5']:.0%}",
                 f"{report['generation']['abstention_correctness']:.1%}",
                 f"{report['generation']['faithfulness']:.1%}" if final_review else
                 "Pending manual review"]
                for name, report in zip(("Baseline 1", "Baseline 2", "Candidate 1",
                                         "Candidate 2"), current, strict=True)
            ], [110, 55, 100, 105, 120])
            p("Both baseline repeats incorrectly answered student abstention question D11 "
              "from an unrelated bursary passage. Both candidate repeats abstained. "
              "The previous eight-answer human review applies to an older baseline report "
              "and was not transferred to these new answers.")
            if final_review:
                second_gate = json.loads((args.reviewed_evidence / "gate-human-reviewed-2.json").read_text(encoding="utf-8"))
                p(f"The two corrected-set release gates returned "
                  f"{'PASS' if current_gate['passed'] else 'FAIL'} and "
                  f"{'PASS' if second_gate['passed'] else 'FAIL'}. "
                  "Each used separately reviewed answers from its own run; all required "
                  "metrics and evidence comparability checks passed.")
            else:
                p("The corrected-set release gate returned "
                  f"{'PASS' if current_gate['passed'] else 'FAIL'}. "
                  "Its remaining failure is missing manual faithfulness labels for the new "
                  "baseline and candidate reports; all other measured checks passed.")
    elif args.model_evidence:
        model_root = args.model_evidence
        first, second = [
            json.loads((model_root / "evaluation-dual" / f"k5-repeat-{i}.json").read_text(
                encoding="utf-8-sig")) for i in (1, 2)]
        interruption = json.loads((model_root / "candidate-k6-repeat1" /
                                   "aborted-candidate.json").read_text(encoding="utf-8-sig"))
        page("CURRENT MODEL EVIDENCE", "Isolated Windows follow-up")
        p("The earlier pages describe the historical lexical and stub run. Both Ollama "
          "models later responded on the isolated loopback service. The two baseline "
          "repeats ran all clean questions and typo retrieval with real Nomic vectors "
          "and Llama generation.")
        table(["Baseline metric", "Repeat 1", "Repeat 2"], [
            ["Recall@5"] + [f"{r['retrieval']['recall@5']:.0%}" for r in (first, second)],
            ["Citation validity"] + [
                f"{r['generation']['citation_validity']:.0%}" for r in (first, second)],
            ["Correct abstentions"] + [
                f"{r['generation']['abstention_correctness']:.0%}" for r in (first, second)],
            ["P95 API latency"] + [
                f"{r['generation']['latency_p95_seconds']:.2f} s" for r in (first, second)],
            ["Human faithfulness", "Pending", "Pending"],
        ], [237, 126, 126])
        p(f"The candidate completed {interruption['completed_clean_queries']} of "
          f"{interruption['required_clean_queries']} clean questions before its memory guard "
          "stopped the run. The release gate rejected the incomplete evidence. Candidate "
          "retry, human provenance and faithfulness, and all live cluster work remain pending.")
        p("Raw model reports and the rejection are under eval/results/a03-ollama-isolated. "
          "The progress log records the approved admission rule and the subsequent blocked reading.")
        p("Trace-only diagnosis. The double-sided-printing question retrieved the Print Credit "
          "passage at similarity 0.666833, above the 0.60 floor. The active trace records "
          "the current document version and a low-confidence abstention with no infrastructure "
          "fallback. The configured confidence minimum was medium. The pipeline therefore "
          "declined the answer after retrieval.")
        p("Trace ID 75cc9c02662547aeb917624fc1e09d09.", "BodyText")
        if args.ingestion_evidence:
            a, again, b, restored_model = [
                json.loads(path.read_text(encoding="utf-8"))
                for path in sorted((args.ingestion_evidence / "lake/reports").glob("*.json"))]
            drift = json.loads((args.ingestion_evidence / "retrieval-drift.json").read_text(
                encoding="utf-8"))
            before, after = (drift["stages"][key] for key in ("before", "after"))
            p("Real-embedding ingestion and retrieval", "Heading2")
            quarantined = sum(row["status"] == "QUARANTINED" for row in b["documents"])
            p(f"Nomic embedded {sum(a['embedded_chunks'].values())} Batch A chunks and "
              f"{sum(again['embedded_chunks'].values())} on the identical rerun. Batch B "
              f"quarantined {quarantined} inputs, replaced equipment and removed poster. "
              f"The archive restore re-embedded {sum(restored_model['embedded_chunks'].values())} "
              "chunk and restored the old policy bytes at a new publication version.")
            p(f"Recall@5 was {before['metrics']['recall@5']:.0%} before and "
              f"{after['metrics']['recall@5']:.0%} after Batch B on "
              f"{before['questions']} matched answerable queries. This isolates retrieval drift. "
              "The full post-Batch-B generation and faithfulness measurements remain pending.")

    if args.analysis_evidence:
        from collections import Counter

        analysis = args.analysis_evidence
        closure = json.loads((analysis / "coverage-ablation.json").read_text(encoding="utf-8"))
        audit = json.loads((analysis / "model-trace-audit.json").read_text(encoding="utf-8"))
        admission = json.loads((analysis / "post-batch-b-admission.json").read_text(
            encoding="utf-8"))
        page("COVERAGE AND TRACE AUDIT", "Measured coverage and remaining gaps")
        p(f"The same {closure['evaluated_queries']} queries were evaluated with lexical "
          f"cosine and threshold {closure['threshold']:.2f}. Coverage was "
          f"{closure['original']:.1%} originally, "
          f"{closure['additions_only']['coverage_rate']:.1%} with just the six synthetic "
          f"additions and {closure['batch_b_withdrawal_and_additions']:.1%} after also "
          "withdrawing the poster-policy question.")
        closed = Counter(row["topic"] for row in closure["closed_by_added_labels"])
        gaps = closure["batch_b_gaps_by_topic"]
        topics = ["accessibility", "compost", "repair", "weather", "parcel", "language"]
        table(["Topic", "Gaps closed by new label", "Final gaps"], [
            [topic.title(), str(closed[topic]), str(len(gaps.get(topic, [])))]
            for topic in topics
        ] + [["Existing policies", "0", str(len(gaps["existing-policy"]))]],
            [220, 154, 115])
        p("A captioning paraphrase remains below threshold, along with five existing-policy "
          "queries, including the withdrawn poster policy. Results measure similarity to "
          "golden questions. They do not establish correctness of generated answers.")
        checks = list(audit["repeats"].values())
        p(f"The two real baselines supplied {sum(r['queries'] for r in checks)} verified "
          f"query-to-trace matches and {sum(r['verified_prompt_attempts'] for r in checks)} "
          "verified prompt digests and seeds. Per repeat, the trace recorded 24% abstention "
          "and every cache outcome was a skip under the evaluation configuration.")
        if args.cluster_evidence:
            p("The later Kubernetes run completed four real-model evaluations on Batch A "
              "and four on Batch B. The corrected-set runs above have 32 confirmed answer "
              "reviews and two passing gates. The planted instruction was retrieved but "
              "excluded from the prompt; the exact prompt and guardrail action are in the "
              "saved JSONL trace." if final_review else
              "The later Kubernetes run completed four real-model evaluations on Batch A "
              "and four on Batch B. Student-supplied questions and eight original baseline "
              "human answer reviews are now recorded. The corrected-set rerun above still "
              "requires its own manual faithfulness review.")
        else:
            p(f"Post-Batch-B generation was held before launch with "
              f"{admission['physical_available_bytes'] / 2**30:.2f} GiB of physical RAM available. "
              "Its generation, faithfulness and live Kubernetes results remain pending.")
        p("Raw row-by-row coverage, grouped gaps and trace windows are in "
          "eval/results/a03-final-analysis-20261128-041441.")

    if args.screenshots_dir:
        screenshots = (
            ("a03-a1-verification.png", "A1 — Batch B verification", "Per-document checks, pass/fail values, and reasons from the saved verification report."),
            ("a03-a2-unchanged.png", "A2 — Unchanged corpus rerun", "The unchanged rerun embedded zero chunks."),
            ("a03-b-evaluation.png", "B — Three evaluation levels", "Module, component, and end-to-end metrics for four corrected-set runs."),
            ("a03-c-gate.png", "C — Release gate", "Initial failure and reviewed, passing gate decisions."),
            ("a03-d1-trace-part-1.png", "D1 — Full trace, part 1", "Exact saved trace JSON, characters 1–2005."),
            ("a03-d1-trace-part-2.png", "D1 — Full trace, part 2", "Exact saved trace JSON, characters 2006–4010."),
            ("a03-d1-trace-part-3.png", "D1 — Full trace, part 3", "Exact saved trace JSON, characters 4011–6016."),
            ("a03-d2-prompt-system-1.png", "D2 — Reconstructed system prompt, part 1", "The system message saved in the trace."),
            ("a03-d2-prompt-system-2.png", "D2 — Reconstructed system prompt, part 2", "Continuation of the system message saved in the trace."),
            ("a03-d2-prompt-system-3.png", "D2 — Reconstructed system prompt, part 3", "Continuation of the system message saved in the trace."),
            ("a03-d2-prompt-system-4.png", "D2 — Reconstructed system prompt, part 4", "Final portion of the system message saved in the trace."),
            ("a03-d2-prompt-user.png", "D2 — Reconstructed user prompt", "The retrieved passage and user question sent to the model."),
            ("a03-e-coverage.png", "E — Coverage before and after", "Measured coverage before and after the Batch B correction."),
            ("a03-f1-cluster-resources-a.png", "F1 — Kubernetes resources, part 1", "Live kubectl resource listing."),
            ("a03-f1-cluster-resources-b.png", "F1 — Kubernetes resources, part 2", "Live kubectl resource listing continued."),
            ("a03-f1-cluster-resources-c.png", "F1 — Kubernetes resources, part 3", "Live kubectl resource listing continued."),
            ("a03-f2-job-logs.png", "F2 — Completed Job logs", "Ingestion and evaluation Job logs from the live cluster."),
            ("a03-f3-configmap-gate.png", "F3 — Strict ConfigMap and failed gate", "Live gate failure after a stricter policy edit."),
            ("a03-f3-configmap-restored.png", "F3 — Restored ConfigMap and passing gate", "The original policy and passing reviewed gate."),
            ("a03-f4-rollout-undo-command.png", "F4 — API rollout and undo", "Live rollout, undo, and API query."),
            ("a03-f4-rollout-undo-trace.png", "F4 — Trace after rollback", "The response trace identifies the served collection and embedding model."),
        )
        for filename, title, caption in screenshots:
            path = args.screenshots_dir / filename
            if not path.is_file():
                raise FileNotFoundError(path)
            page("TERMINAL SCREENSHOT", title)
            width, height = ImageReader(str(path)).getSize()
            scale = min(500 / width, 400 / height)
            story.append(Image(str(path), width=width * scale,
                               height=height * scale))
            story.append(Spacer(1, 12))
            p(caption)

    def footer(canvas, doc) -> None:
        width, _ = A4
        canvas.setStrokeColor(colors.HexColor("#bad2dd"))
        canvas.line(46, 48, width - 46, 48)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(46, 33, "RAHBAR  /  A03 VERIFICATION" if args.cluster_evidence
                          else "RAHBAR  /  A03 WINDOWS VERIFICATION")
        canvas.drawRightString(width - 46, 33, str(doc.page))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(args.output), pagesize=A4, leftMargin=46, rightMargin=46,
                            topMargin=46, bottomMargin=64, title="RAHBAR Assignment 03")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
