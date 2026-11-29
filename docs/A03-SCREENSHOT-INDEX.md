# Assignment 03 screenshot appendix

The named [PDF report](../output/pdf/RAHBAR-A03-Taha-Urfan-24I-3083.pdf) has eight body pages followed by 21 uncropped Windows Terminal captures. Each capture shows the command and its output. Long trace and resource listings are split into consecutive captures. The report generator lists them in A–F order.

| Handout item | Terminal captures | Source evidence |
|---|---|---|
| A — verification and unchanged rerun | `a03-a1-verification.png`, `a03-a2-unchanged.png` | `eval/results/master-a03-ingest-20261128-035104/lake/reports/` |
| B — three evaluation levels | `a03-b-evaluation.png` | `eval/results/a03-cluster-evaluation-20261128-192957/reviewed-eval-rerun/` |
| C — failed and passed gate | `a03-c-gate.png` | Same directory; `kubernetes-gate-human-reviewed.json` is the passing live Job result. |
| D — full trace and reconstructed prompt | `a03-d1-trace-part-1.png` through `part-3.png`; `a03-d2-prompt-system-1.png` through `-4.png`; `a03-d2-prompt-user.png` | `eval/results/a03-cluster-evaluation-20261128-192957/traces-post-review/`; trace ID `d1a2e6039d514d6d858dfbac93695af7`. |
| E — coverage before and after | `a03-e-coverage.png` | `eval/results/a03-final-analysis-20261128-041441/coverage-ablation.json` |
| F — Kubernetes state, Job logs, ConfigMap gate, rollout and undo | `a03-f1-cluster-resources-a.png` through `-c.png`; `a03-f2-job-logs.png`; `a03-f3-configmap-gate.png`; `a03-f3-configmap-restored.png`; `a03-f4-rollout-undo-command.png`; `a03-f4-rollout-undo-trace.png` | Live namespace `rahbar-handoff-a03`; saved cluster artifacts under `eval/results/a03-cluster-evaluation-20261128-192957/`. |

The A–E commands print archived result data or saved traces. The F commands query or mutate the live Minikube namespace. The strict gate was deliberately failed and then the original ConfigMap was restored. The API rollout was undone; the response trace records the served collection and embedding model.
