# Assignment 03 terminal screenshots

Captured from a visible Windows PowerShell terminal on 28 November 2026. The images show command output and are embedded in the named A03 PDF. The evaluation screenshot shows a failed gate; it is not a passing release claim.

- [a03-cluster-live.png](a03-cluster-live.png): Live `kubectl get deploy`, compact PVC status, and node readiness. SHA-256 `269d1fd4f0424c6183409f5f66c5dee84be90be447b47d4159d3822420a81556`.
- [a03-evaluation-gate.png](a03-evaluation-gate.png): Four saved real-model reports, same golden hash, and the failed evaluator Job. SHA-256 `1519e02c6d341ae215a4f56173fa6fc8fc66bcf4096b7face4aa08fd4be5992a`.
- [a03-rollout-trace.png](a03-rollout-trace.png): Live rollout history and saved rollback response and trace ID. SHA-256 `f0385973932c7c3b0f6eecfc35cbee33d92e4eb8fc87a889d4ed8a4da3974e68`.
- [a03-network-policy.png](a03-network-policy.png): Live Calico probe pods: evaluator request succeeded; untrusted request timed out. SHA-256 `abe45c35662f14428e89a8d8dd0265dcdf151460f90f4b052f9aea8236c6a595`.
