# A02 verification in `rahbar-fresh`

**Run date:** 28 November 2026 (PKT). **Base:** `87cdbf6148d9dba0675c00f6b62c1d6f6cbf20a5` plus the working-tree A02 fixes. Local Windows verification is recorded below. Live acceptance remains pending.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Corpus | All 9 files matched the committed SHA-256 manifest | [Corpus hashes](evidence/a02-fresh/corpus-sha256.txt) |
| Extraction | 501 chunks, 41 OCR pages, 23 extracted tables. 64,078 source words and 65,901 stored words (1.028x). | [Per-document measurements](evidence/a02-fresh/real-corpus-extraction.json) |
| API tests | 139 passed, 98.03% line coverage. One Starlette TestClient deprecation warning. | [API pytest](evidence/a02-fresh/api.txt) |
| Indexer tests | 128 passed, 95.91% line coverage. Native Tesseract 5.5.4 with English data enabled. | [Indexer pytest](evidence/a02-fresh/indexer.txt) |
| Evaluator and corpus tests | 33 passed, including page spans, order-independent nDCG, incomplete reports, and a changed corpus file | [Evaluator and corpus pytest](evidence/a02-fresh/eval.txt) |
| Static verification | Ruff and both mypy runs passed. Submission checker: 166 passed, 3 warnings, 0 failures. | [Ruff](evidence/a02-fresh/lint.txt), [API mypy](evidence/a02-fresh/mypy-api.txt), [indexer mypy](evidence/a02-fresh/mypy-indexer.txt), [checker](evidence/a02-fresh/checker.txt) |
| Kubernetes schema | Kubeconform strict validation: 30 dev, 33 CI and 30 prod resources, all valid, zero skipped | [Kubeconform](evidence/a02-fresh/kubeconform.txt) |
| Loopback runtime | Uvicorn served the UI, health, readiness, ask and metrics endpoints. Request ID propagated. Short input returned 422. Uses built-in stubs. | [HTTP run](evidence/a02-fresh/local-api.json), [JSON stdout](evidence/a02-fresh/local-api.log), [Prometheus](evidence/a02-fresh/local-metrics.prom), [browser capture](evidence/a02-fresh/local-ui-stub.png) |
| Dependencies unavailable | Real Chroma and Redis clients pointed at reserved non-listening loopback ports. `/healthz` returned 200 and `/readyz` returned 503 with both dependency names. | [Response](evidence/a02-fresh/local-dependencies-unavailable.json) |
| A02 gate negative control | Actual evaluator against the loopback stub API exited `1`. It detected degraded retrieval and the missed abstention. The fixture baseline hash was unchanged. | [Gate output](evidence/a02-fresh/local-stub-gate-negative.txt) |
| Ollama | `/api/version` and `/api/tags` returned HTTP 200. Version `0.40.17`. Both required models returned 404 on `/api/show`. | [Ollama probe](evidence/a02-fresh/ollama-local-health.json) |

## Reproduce on Windows

Run from the checkout root in PowerShell. Add an installed Tesseract 5.5 executable to `PATH` and confirm `tesseract --list-langs` includes `eng`. Use a fresh extraction output filename. An independent invocation of the extraction script reproduced every saved per-document count.

```powershell
python -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install -r api/requirements-dev.txt -r indexer/requirements-dev.txt
& $py -m pip check
& $py -m ruff check api indexer eval corpus scripts/verify_a02_corpus.py
Push-Location api
& $py -m pytest -q -rs --cov=app --cov-fail-under=60
& $py -m mypy app
Pop-Location
$env:REQUIRE_TESSERACT = '1'
Push-Location indexer
& $py -m pytest -q -rs --cov=pipeline --cov-fail-under=60
& $py -m mypy pipeline
Pop-Location
& $py -m pytest -q -rs eval corpus
& $py -B scripts/check_submission.py
& $py -B corpus/fetch.py --dest corpus/raw
& $py -B corpus/fetch.py --verify --dest corpus/raw --manifest corpus/MANIFEST.md
& $py -B scripts/verify_a02_corpus.py --out .venv/a02-extraction.json
```

For the browser smoke run, use `./scripts/dev.ps1 dev`, open `http://127.0.0.1:8000/`, and ask a question. The built-in stub answer is marked in the UI. Check `/healthz`, `/readyz`, and `/metrics` at the same address.

## Live acceptance still needed

- A supported disposable Linux runner, working Docker daemon, a dedicated Kubernetes context and cluster identity, a policy-enforcing CNI, Ingress, metrics-server, and persistent storage.
- `nomic-embed-text` and `llama3.2:3b` on the designated Ollama host, with pod-to-host access. Verify embeddings, generation, Chroma activation, Redis cache behavior and the real-corpus golden set.
- Build and scan all three container images. On the approved disposable cluster, record Job completion, ready API endpoints, NetworkPolicy enforcement, pin mismatch and recovery, resource use, reindexing, and rollout/undo.
- Record the red-to-green eval-gate PR evidence and a successful SHA-tagged CD run after authorization for the applicable GitHub and publishing actions.

Historical metrics in `eval/results.json` remain historical. The browser screenshot and negative-control run are local diagnostics. A02 live acceptance stays pending while authorized A03 Windows work proceeds. The A03 diagnostic runs are tracked separately in [A03 verification](A03-VERIFICATION.md).


## Portable build, scan and live evidence

Run the repository commands on a compatible Linux host after confirming Docker engine
access, Trivy, kubectl, Minikube with Calico and ingress/metrics-server, a default
StorageClass, and cluster-reachable Ollama. Record tool versions using
`docker version`, `trivy --version`, `kubectl version` and
`minikube version`. Keep the current Windows Ollama listeners out of scope.

```sh
out="eval/results/a02-live-$(date -u +%Y%m%dT%H%M%SZ)"
python -m scripts.a02_acceptance --output "$out/build-scan" build-scan
```

The helper builds all three images with fresh local tags and records each command, stdout,
stderr and exit code. It captures unfiltered Trivy JSON plus severity counts and the
separate fixable HIGH/CRITICAL gate. The generated tags are for build evidence. Use the
development tags or authorized immutable SHA tags from the deployment procedure.
The Windows attempt stopped at Docker preflight with exit 2. [Raw probe](../eval/results/master-a02-20261128-035046-build/steps.json).

After authorizing a disposable context, follow the README's Minikube setup, image loading
and apply order. Set `ctx` to that verified context and `ingress` to the actual
Ingress base URL. The commands below collect current state and run the real-corpus gate
into a new result path.

```sh
kubectl config current-context
kubectl --context "$ctx" -n rahbar wait --for=condition=complete job/indexer --timeout=30m
python -m scripts.a02_acceptance --output "$out/cluster" cluster --context "$ctx"
python -m eval.run_eval --api "$ingress" --host rahbar.local --golden eval/golden.yaml --baseline eval/baseline.json --out "$out/real-corpus.json"
```

In a separate terminal, run
`kubectl --context "$ctx" -n rahbar port-forward svc/api 18080:8000`.
Then use `curl --fail --show-error http://127.0.0.1:18080/readyz` and
`curl --fail --show-error http://127.0.0.1:18080/metrics`. The Ingress only
routes `/api` to the API, so the direct service port is needed for probes.

The collector reads workload/PVC state, endpoints, policies, usage, rollout, events and
indexer logs. Its exit status covers the collection commands. Live acceptance also
requires separate before/after captures of Chroma PVC persistence, Redis cache behavior,
allowed API and denied UI connectivity to Chroma, embedding-pin mismatch and recovery,
a fresh reindex, traffic during rollout and recovery after undo. Run mutation and failure
injection steps only on the authorized disposable context. Keep GitHub branch
protection evidence, negative-to-green PR, CD and Docker Hub publication pending until
the remote actions are approved and executed.

