
# A02 and A03 acceptance matrix

The two assignment handouts control acceptance. The master plan governs execution order
and permissions. A03's requirement to compare an LLM judge with eight human labels applies
if an LLM judge is used. This project uses direct human review for faithfulness. The
planted document instruction is exercised at retrieval time under Part D. The two-account
approval covers the account workflow. Group identities and actual contributions come from
the students and instructor.

| Requirement | Status | Implementation and verification | Evidence or remaining action |
|---|---|---|---|
| A02 §§2, 3.1 corpus and indexing | PASS locally | corpus/fetch.py, indexer/pipeline. Use the SHA-256 and extraction commands in the A02 guide. | [Nine corpus hashes and extraction](evidence/a02-fresh/). Live Job remains below. |
| A02 §§3.2–3.5 API, Redis caching and grounded generation | PARTIAL | api/app, pytest api/tests. Use the A02 evaluator against the real Ingress. | [Local loopback, unit and negative control evidence](evidence/a02-fresh/). Real-corpus generation, cache hits and reindex invalidation need the live stack. |
| A02 §§4.1–4.8 topology and operations | BLOCKED live | k8s/base and overlays. Use the A02 Linux procedure and read-only cluster collector. | [Static schema evidence](evidence/a02-fresh/kubeconform.txt) and [historical cluster records](evidence/). Current persistence, pin/recovery, NetworkPolicy probes, metrics under load, rollout/undo require a cluster. |
| A02 §§5.1–5.5 golden set, gate and failure analysis | PARTIAL | eval/golden.yaml, eval/run_eval.py and docs/FAILURE-ANALYSIS.md. See the exact ingress evaluation command in the A02 guide. | Local gate-rejection and [historical tuning](PIPELINE.md) retained. A fresh full-corpus real-model run needs safe resources and live dependencies. |
| A02 §6 CI, image builds and Trivy | BLOCKED live | .github/workflows and scripts/a02_acceptance.py. The targeted workflow-contract test checks release triggers and dependencies. | The local Docker engine probe failed. Fresh scans, a red-to-green PR, protected approval and SHA-tagged CD require infrastructure and remote authorization. |
| A02 §§7–8 engineering notes and submission | PARTIAL | docs/ENGINEERING-NOTES.md, docs/AI-USAGE.md, and python -B scripts/check_submission.py. | [Current mechanical checker](../eval/results/master-submission-check.txt). Current CD and image links remain open. Confirm deadline/extension with the instructor. |
| A03 A1/A2 verification, incremental updates, Batch B and restore | PASS locally | indexer/pipeline/ragops.py. See the guarded Ollama/Nomic run commands in the A03 guide. | [Native Chroma and real embeddings](../eval/results/master-a03-ingest-20261128-035104/). Cluster PVC and scheduled writer are separate. |
| A03 B1 dataset counts, authorship and review | PARTIAL | eval/golden.jsonl, python -m eval.a03 golden-audit, source and review worksheet below. | Synthetic counts measured. Eight human-authored and eight genuinely reviewed synthetic items pending. |
| A03 B2–B6 evaluation and reproducibility | PARTIAL | eval/a03.py and scripts/a03_ollama_windows.py. Two fixed-seed clean and typo baseline repeats. | [Two real baseline reports](../eval/results/a03-ollama-isolated/evaluation-dual/). Human faithfulness pending. |
| A03 C1–C3 controlled change, gate and release | BLOCKED for qualification | eval/a03.py gate, scripts/a03_windows_preflight.py, scripts/a03_promote.py. Commands in A03 guide and Kubernetes runbook. | [Candidate failure and rejection](../eval/results/a03-ollama-isolated/candidate-k6-repeat1/). Full top-k 6 retry needs later explicit approval and 4.5 GiB sustained admission. No passing decision or live promotion exists. |
| A03 D1–D4 JSON traces, inspection, metrics and guardrail | PARTIAL | api/app/services/ragops_trace.py and python -m eval.a03 trace. | [Local exclusion trace](../eval/results/a03-windows-verified/trace-lookup.json) and [window report](../eval/results/a03-windows-verified/06-trace-window.json). [Model trace windows](../eval/results/a03-final-analysis-20261128-041441/model-trace-audit.json) reconcile 50 responses and 40 prompt attempts. Live cluster stdout and persisted traces pending. |
| A03 D5 trace-only diagnosis | PASS locally | python -m eval.a03 trace traces/a03-ollama-isolated-dual --id 75cc9c02662547aeb917624fc1e09d09. | Print Credit passage cleared the retrieval floor. The trace shows a low-confidence abstention with no fallback. See the updated report. |
| A03 E1/E2/E4 coverage, gaps and closure | PASS locally | python -m eval.a03 coverage using the 40 queries and added-question file in the A03 guide. | [Controlled six-question analysis](../eval/results/a03-final-analysis-20261128-041441/coverage-ablation.json) records 60%, 87.5% with only additions, and 85% with the poster withdrawal. All 40 queries and six remaining gaps are accounted for. |
| A03 E3 Batch B drift | PARTIAL | Run the full Part B evaluator against the post-B index as described in the A03 runbook. | [Lexical diagnostic](../eval/results/a03-windows-verified/04-lexical-retrieval.json) and new Nomic ingestion. [Real 19-query drift comparison](../eval/results/master-a03-ingest-20261128-035104/retrieval-drift.json). [Full post-Batch-B generation blocked at 1.96 GiB](../eval/results/a03-final-analysis-20261128-041441/post-batch-b-admission.json). Human review of those responses follows generation. |
| A03 F1–F5 live Kubernetes | BLOCKED | [A03 runbook](../k8s/README.md), overlays, evaluation Job and promotion script. | Prior 44-resource schema validation. Live PVCs, Jobs, measured usage, NetworkPolicy behavior, threshold change, promotion/undo and screenshots pending. |
| A03 G report and submission | PARTIAL | scripts/a03_report.py and updated eight-page PDF. See progress log command. | [Current PDF](../output/pdf/RAHBAR-A03-submission-draft-with-evidence.pdf). Genuine identities, contributions and cluster screenshot appendix pending. |

## Human input checkpoint

Use the [consolidated human completion package](../HUMAN-COMPLETION-PACKAGE.md). It provides the eight authorship blanks, eight synthetic reviews, eight real baseline answer decisions, the future post-Batch-B worksheet, and the group and approval confirmations. All human decisions remain pending.

## Final handout reconciliation

- A02 sections 2?3 are covered by the corpus, pipeline, cache, grounding and local-evidence rows. Sections 4?6 require live Kubernetes and GitHub Actions proof in addition to the local collector and measured history. To submit under section 8, verify the current CD run, SHA-tagged Docker Hub images, committed evaluation results and the actual accepted submission date.
- A03 Parts A and B are mapped separately for ingestion, model measurements and human provenance. Part C still requires the complete candidate and a genuine passing decision. Part D has real baseline traces and a local planted-instruction demonstration. Its cluster traces and metrics remain pending. Part E's 40-query coverage and six-label closure are verified. The full E3 post-Batch-B Part B rerun remains open.
- A03 Parts F and G still need live Jobs, storage, threshold-change evidence, promotion and undo, and the genuine cluster screenshot appendix. The eight-page report body is ready for actual identities, contribution facts and the remaining measurements.
- Confirm submission availability with the instructor if needed. Review the bundled human inputs above in one pass. Release qualification and publication require their existing approval boundaries.
