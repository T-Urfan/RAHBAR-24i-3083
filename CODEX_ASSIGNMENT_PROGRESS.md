# RAHBAR assignment progress

## A02 local implementation and verification - 28 November 2026 (PKT)

**Working checkout:** `rahbar-fresh`. Base `87cdbf6148d9dba0675c00f6b62c1d6f6cbf20a5`. The owner directed work to continue in the fresh checkout and left the original checkout out of scope.

**Implemented**

- Corrected the indexer Docker build context and the matching fixture baseline in `Makefile`.
- Enforced the committed corpus checksums in the real-corpus Kubernetes Job and CronJob init containers.
- Added page-span propagation, JSONL validation, recall by question type, order-independent nDCG, and strict A02 gate validation. Guarded baseline updates against failing runs.
- Added regressions for retrieval metadata, overlapping labels, incomplete reports, and changed corpus bytes. Wired the corpus tests into CI, CD, Makefile and the PowerShell test target.
- Restored a bounded CD retry for the Ingress admission webhook race. Corrected the README deployment and test commands.

**Completed and verified locally**

- 139 API tests at 98.03% line coverage. 128 indexer tests at 95.91%, with real OCR enabled. 33 evaluator and corpus tests.
- Ruff, both mypy scopes, submission checker (166 passed, 3 warnings, 0 failures), and strict schema validation of all 93 rendered Kubernetes resources.
- All 9 corpus checksums matched. Real extraction and chunking: 501 chunks, 41 OCR pages, 23 tables. A separate run of the documented extraction command matched every per-document count.
- Actual loopback HTTP and UI smoke in stub mode, Prometheus output, request ID propagation, dependency-unavailable readiness, and a controlled evaluator rejection. Ollama health and installed-model inventory observed.

**Evidence**

- [A02 verification and reproduction instructions](docs/A02-VERIFICATION.md).
- [Raw local evidence and genuine browser screenshot](docs/evidence/a02-fresh/).
- [Three-page A02 local verification PDF](output/pdf/RAHBAR-A02-verification-2026-11-28.pdf), including the browser screenshot appendix.

**Implemented but awaiting live verification**

- Container builds and scans, verified cluster deployment and rollout, release gate against the indexed real corpus, and CI/CD changes.

**Blocked / pending**

- No disposable Linux runner is currently provisioned. The Windows Docker engine endpoint is unavailable. Ollama is running locally without either required project model.
- Required cluster, model-backed answers, CI/CD, and submission evidence remain open. A02 is not yet submission-ready.

**Next checkpoint:** provision the authorized disposable Linux runner and capture the A02 live acceptance evidence. A03 implementation has not started.


## 28 November 2026 PKT — A03 Windows checkpoint

Continued in `rahbar-fresh` under the user's local execution authorization.
Reviewed `Assignment_03.pdf` as the specification and corroborated it against
`Assignment_03.txt`. The existing A02 local results were retained. A03 runs do not
change A02 live acceptance.

| Scope | State | Actual result |
|---|---|---|
| A02 local baseline | PASS | Original local evidence is retained in `docs/evidence/a02-fresh/`. Shared-code regressions passed after A03 changes. |
| A02 container image builds and Trivy scans | BLOCKED | Docker Desktop Linux engine pipe is unavailable. |
| A02 cluster deployment and behavior | BLOCKED | No Kubernetes context or reachable API. Pending items include ready endpoints, ingress and pod-to-Ollama connectivity, live Chroma/Redis, reindex, persistent data, NetworkPolicy, embed-pin mismatch/recovery, resource sampling, monitoring, and rolling update/undo. |
| A02 model-backed full corpus | BLOCKED | The 21-question real corpus and release gate still require real embeddings, generation, valid citations and abstention evidence. Both model tags are absent. |
| A02 live PR and CD | BLOCKED | Real red-to-green evaluator PR and SHA-tagged build/deploy evidence require an authorized GitHub workflow and publishing target. |
| A03 A1 ingestion verification | PARTIAL | Batch B quarantined five inputs in real native-Chroma run. Quality, completeness, exact copies and recency were exercised. Near-duplicate check was demonstrated with test-only lexical vectors. Ollama version needs verification. |
| A03 A2 incremental and archive | PASS | Batch A had 12 chunks. Identical rerun embedded zero. Batch B had 18 active chunks. Equipment was the only replacement, poster had zero active chunks, and archived equipment bytes were restored as a new version. |
| A03 B golden dataset | PARTIAL | 25 synthetic questions, 20 with document/page ground truth, 5 hard and 5 unanswerable. Genuine authorship of 8 items plus human review of 8 synthetic items remain pending. The dataset audit failed as expected. |
| A03 golden authorship/review audit | FAIL | The measured audit found zero human-written and zero human-reviewed entries. |
| A03 B Ollama suite | BLOCKED | Ollama 0.40.17 answered the model inventory query with an empty list. Two attempts wrote BLOCKED results with no model quality scores. |
| A03 C release | PARTIAL | Actual shadow copy and ranking comparison verified in Chroma. Missing-model gate exited 1. Genuine degraded and passing candidates, human reviews and cluster promote/undo remain pending. |
| A03 D trace | PASS | ASGI requests exercised actual lexical Chroma retrieval and captured the exact prompt submitted to Ollama. The planted instruction was excluded. The provider returned HTTP 404 with the generation model absent. |
| A03 D5 and E3 model diagnostics | PARTIAL | Trace-only reasoning and Batch A/B ranking comparisons use lexical evidence. Part B model trace and Batch B model drift remain pending. |
| A03 E coverage | PASS | On 40 simulated queries, lexical coverage rose from 60% to 85%. The 85% gate exited 0 after labeled coverage was added and 1 on an unchanged negative control. |
| A03 F Kubernetes | BLOCKED | 43 overlay resources and one standalone evaluation Job schema-validated. Image builds, persistence, scheduled execution, policy and rollout enforcement, cluster metrics and screenshots remain pending. |
| A03 G report | PARTIAL | Six-page Windows report prepared. Actual names/roll numbers, contributions, human reviews and cluster screenshot appendix remain pending. |

**Measured regression results.** 139 API tests, 131 indexer tests, and 39 evaluator/corpus
tests passed. Ruff and both mypy scopes passed. The API suite reported one TestClient
deprecation warning. A repository-local pytest temporary directory was used because the
Windows user-wide pytest temporary directory denied access. New ingestion filenames
were also verified against Windows long paths.

**Artifacts.** See [A03 verification](docs/A03-VERIFICATION.md), [local run evidence](eval/results/a03-windows-verified/),
[validation logs](eval/results/a03-validation/), [synthetic traces](traces/a03-windows-verified/),
[Kubernetes runbook](k8s/README.md) and [the Windows verification PDF](output/pdf/RAHBAR-A03-windows-verification-2026-11-28.pdf).

**Release decision.** Hold pending model-qualified and live Kubernetes evidence.
The next acceptance step is to run the canonical suite with both models on an authorized
stack and complete the actual human labeling. No runner or remote GitHub access was assumed.


## 28 November 2026 PKT — Ollama and golden-set follow-up

| Scope | State | Actual result |
|---|---|---|
| Ollama storage and memory preflight | PASS | Ollama 0.40.17 is running. D: had about 113 GiB free. Before the pull, Windows had about 2.4 GiB free RAM out of 15.8 GiB visible. |
| Ollama model installation | BLOCKED | The Windows user setting names D:\OllamaModels, but the running process started with the default C: model directory. The first embedding download was cancelled when this discrepancy was confirmed. The generation download did not start. The model inventory remains empty. Approval is pending for an isolated loopback instance using the existing D: directory. |
| Golden-set drafts and human review | PARTIAL | Read the eight Batch A policies and prepared eight AI-authored drafts plus a separate worksheet for eight existing synthetic questions. The drafts are pending approval. The stored golden JSONL has not been edited. Human-authored entries and completed human decisions remain pending. |
| Fixed-seed canonical evaluation and release experiment | BLOCKED | Added a local loopback runner using native Chroma and the existing evaluator. Verified its imports, argument help and Ruff. Model-backed evaluation and release decisions require the models and genuine human review. |
| Kubernetes acceptance | BLOCKED | No live cluster evidence was collected. |

[A03 golden review worksheet](docs/A03-GOLDEN-REVIEW.md) · [Ollama preflight and runtime storage evidence](eval/results/a03-ollama-windows/)


## 28 November 2026 PKT — Authorized isolated Ollama run

The existing instance was observed on `127.0.0.1:11434`. The new instance
used the supported foreground command below with process-local environment variables.

```powershell
$env:OLLAMA_HOST='127.0.0.1:11435'
$env:OLLAMA_MODELS='D:\OllamaModels'
$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:OLLAMA_NUM_PARALLEL='1'
ollama serve
```

Before either pull, Windows reported one listener for the new process, on
`127.0.0.1:11435`. The server startup log reported `OLLAMA_MODELS:D:\OllamaModels`.
The new and existing instances both reported empty inventories at that checkpoint.
The D: drive had 121,317,134,336 bytes free. Windows reported 2,697,392 KiB of free
physical memory and 5,577,468 KiB of free virtual memory. [Pre-pull evidence](eval/results/a03-ollama-isolated/before-pulls.json).

The two allowed downloads were run serially. The guard samples native memory and disk
availability every five seconds. It stops its own command if commit headroom falls
below 1 GiB, physical availability stays below 768 MiB for three samples, D: free
space falls below 5 GiB, or C: free space falls below 1 GiB.

```powershell
$env:OLLAMA_HOST='127.0.0.1:11435'
$py=(Resolve-Path '.venv/Scripts/python.exe').Path
$ollama=(Get-Command ollama.exe).Source
$dir='eval/results/a03-ollama-isolated'
& $py -m scripts.a03_windows_guard --samples "$dir/nomic-pull-resources.jsonl" --output "$dir/nomic-pull.txt" -- $ollama pull nomic-embed-text
& $py -m scripts.a03_windows_guard --samples "$dir/llama-pull-resources.jsonl" --output "$dir/llama-pull.txt" -- $ollama pull llama3.2:3b
ollama list
Invoke-RestMethod 'http://127.0.0.1:11435/api/tags'
```

The staged inference and evaluation commands target the isolated endpoint. The
runtime needs both real inference checks to pass before starting the evaluator.

```powershell
$env:PYTHONPATH=(Resolve-Path '.venv/a03-engine').Path + ';' + (Resolve-Path api).Path
& $py -m scripts.a03_windows_guard --samples "$dir/smoke-resources.jsonl" --output "$dir/smoke-stdout.txt" -- $py -m scripts.a03_ollama_smoke --port 11435 --output "$dir/model-smoke.json"
& $py -m scripts.a03_windows_guard --samples "$dir/evaluation-resources.jsonl" --output "$dir/evaluation-stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --scratch '.venv/a03-isolated-model-eval' --results "$dir/evaluation" --traces 'traces/a03-ollama-isolated' --top-k 5 6 1 --runs 2 --seed 3083
```

The original instance and its model directory were left in place. Kubernetes
acceptance remains BLOCKED. The human-written golden questions and manual review
labels remain outstanding.


### Verified model installation and corrective retry

Both serial pulls exited 0. The isolated inventory showed only the two requested
models. Nomic occupied 274,302,450 bytes and Llama 2,019,393,189 bytes according to
the API. A real embedding call returned one finite 768-dimensional vector, and a
real Llama chat call with a 4,096-token context returned the requested JSON.
The smoke run observed a brief low-memory sample and then recovered when the model
unloaded. [Inventory](eval/results/a03-ollama-isolated/inventory-after-pulls.json) ·
[Inference proof](eval/results/a03-ollama-isolated/model-smoke.json).

The 4,096-token benchmark was stopped by the physical-memory guard before its
first complete evaluation report. Its lowest observed physical-memory sample
before the stop was 597,979,136 bytes. The working model instances were unloaded
on the isolated endpoint. The existing endpoint still reported an empty inventory
and the original listener PID was unchanged.

A retry resumed at 2,048 context tokens, keeping seed 3083 and the same data, models,
top-k settings and stop thresholds across the runs.

```powershell
& $py -m scripts.a03_windows_guard --samples "$dir/evaluation-2048-resources.jsonl" --output "$dir/evaluation-2048-stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --num-ctx 2048 --scratch '.venv/a03-isolated-model-eval-2048' --results "$dir/evaluation-2048" --traces 'traces/a03-ollama-isolated-2048' --top-k 5 6 1 --runs 2 --seed 3083
```


### Measured performance and resident-model retry

The single-resident 2,048-token trial produced seven full real query traces, then
was stopped to remove repeated model reloads and redundant noisy generation.
The first five completed queries ranged from 40.9 to 55.4 seconds. The traces
remain under `traces/a03-ollama-isolated-2048/`.

The isolated listener was restarted with `OLLAMA_MAX_LOADED_MODELS=2`,
keeping `OLLAMA_NUM_PARALLEL=1` and the same loopback address and D: model
directory. A second smoke test verified both real model calls and saw both runners
resident at 2,048 context tokens with 1,689,198,592 bytes of free physical memory at exit.
The C: service PID and inventory were independently checked. [Binding and inventory](eval/results/a03-ollama-isolated/dual-server-binding.json) · [Dual smoke](eval/results/a03-ollama-isolated/dual-smoke.json).

The local typo experiment now computes ranking from real Nomic vectors and native
Chroma under the same pinned collection, top k and supersession filter. Every clean
question still runs the real end-to-end API. A targeted check matched the retrieval-only
metrics to the established ranking calculations. Quality fallbacks remain measurable
and only infrastructure fallbacks block a run. No completed test suites were rerun.

```powershell
$env:OLLAMA_HOST='127.0.0.1:11435'
$env:OLLAMA_MODELS='D:\OllamaModels'
$env:OLLAMA_MAX_LOADED_MODELS='2'
$env:OLLAMA_NUM_PARALLEL='1'
ollama serve

& $py -m scripts.a03_windows_guard --samples "$dir/dual-smoke-resources.jsonl" --output "$dir/dual-smoke-stdout.txt" -- $py -m scripts.a03_ollama_smoke --port 11435 --num-ctx 2048 --keep-loaded --output "$dir/dual-smoke.json"
& $py -m scripts.a03_windows_guard --samples "$dir/evaluation-dual-resources.jsonl" --output "$dir/evaluation-dual-stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --num-ctx 2048 --scratch '.venv/a03-isolated-model-eval-dual' --results "$dir/evaluation-dual" --traces 'traces/a03-ollama-isolated-dual' --top-k 5 6 1 --runs 2 --seed 3083
```


### First finished model-backed repeat

**PARTIAL.** The first top-k 5 repeat produced all 25 clean API responses and 25
seeded typo retrieval results. It measured recall@3, recall@5, MRR and nDCG@5 of
1.0 on the clean set, citation validity 1.0, five correct abstentions out of five,
and p95 latency 23.64 seconds. The embedding similarity gap was 0.37254.
Faithfulness remains unset. The human review template was tied to eight actual
answer hashes and citations in that report. [Raw baseline](eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-1.json) · [Answer worksheet](docs/A03-ANSWER-REVIEW.md).


### Completed baseline pair and checkpointed candidate runs

**PARTIAL.** Both top-k 5 repeats finished their 25 clean and 25 noisy cases at
seed 3083. Clean recall@3, recall@5, MRR and nDCG@5 were 1.0 in both.
Citation validity and abstention correctness were 1.0 in both, and p95 latency
was 23.64 and 24.71 seconds. The 0.37254 embedding gap repeated without change.
No human faithfulness score is recorded. [Repeat 1](eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-1.json) · [Repeat 2](eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-2.json) · [Metric deltas](eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-delta.json).

The guard stopped the benchmark again at the start of the top-k 6 candidate
after three consecutive low-physical-memory samples. The completed baseline
reports and original Chroma collections survived. After both isolated runners
unloaded, available physical memory recovered to about 3.36 GiB. The runner now
opens those same collections using their saved fingerprint and reads the completed
baseline pair. Candidate repeats run in separate processes, with model unload and
resource recovery between runs. The guard thresholds are unchanged.

```powershell
foreach ($k in @(6,1)) {
    foreach ($repeat in @(1,2)) {
        $name="candidate-k$k-repeat$repeat"
        & $py -m scripts.a03_windows_guard --samples "$dir/$name-resources.jsonl" --output "$dir/$name-stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --num-ctx 2048 --scratch '.venv/a03-isolated-model-eval-dual' --baseline-results "$dir/evaluation-dual" --results "$dir/$name" --traces "traces/a03-ollama-isolated-$name" --top-k $k --runs 1 --first-repeat $repeat --seed 3083
        $rc=$LASTEXITCODE
        ollama stop llama3.2:3b
        ollama stop nomic-embed-text
        if ($rc -ne 0) { exit $rc }
        Start-Sleep -Seconds 8
    }
}
```


### Final result of the guarded Windows run

| Scope | State | Evidence |
|---|---|---|
| Isolated service and both model downloads | PASS | Ollama 0.40.17 listened on 127.0.0.1:11435 and used D:\OllamaModels. Exactly the two requested tags appeared. The original 11434 listener retained PID 4012 and had zero tags at the final check. |
| Real model inference | PASS | A finite 768-value Nomic response and valid schema-constrained Llama JSON were recorded in model-smoke.json. The dual-residency smoke also passed. |
| Fixed-seed canonical baseline | PARTIAL | Both real repeats completed all cases. Each measured 100% recall@5, citation validity and abstention correctness. Human faithfulness and dataset authorship/review remain outstanding. |
| Top-k 6 candidate | BLOCKED | The separate retry completed 17 of 25 clean requests. The resource guard stopped it at 493,072,384 available physical bytes (about 470 MiB). No final candidate scores were calculated. Top-k 1 was not started. |
| Interrupted-candidate release gate | FAIL | The real incomplete candidate was rejected with exit code 1. Full candidate metrics, human faithfulness and golden-set provenance are still required for a passing decision. |
| Kubernetes acceptance | BLOCKED | No live cluster actions were run. |

```powershell
& $py -m eval.a03 gate --baseline "$dir/evaluation-dual/k5-repeat-1.json" --candidate "$dir/candidate-k6-repeat1/aborted-candidate.json" --policy k8s/overlays/a03/policy.json --output "$dir/candidate-k6-repeat1/gate-interruption.json"
```

The isolated server remains on its verified loopback port with both model runners
unloaded after the guard stop. The saved Chroma collections and measured baseline
reports are available for a later candidate run when more memory is available.
The eight entries in [the answer worksheet](docs/A03-ANSWER-REVIEW.md) have identical
answer hashes and citation lists in both baseline reports. No human decisions have
been entered. [Current verification summary](docs/A03-VERIFICATION.md#isolated-model-results).


## 28 November 2026 PKT — Candidate memory review

The top-k 6 attempt stopped on physical RAM pressure. It started with 3.40 GiB
available and ended after three five-second samples at 667.4, 645.4 and 470.2 MiB,
all below the 768 MiB guard. At the stop, commit headroom was 3.24 GiB, C: had
3.69 GiB free and D: had 109.15 GiB free. The 17 completed requests had zero
recorded fallbacks. The preceding process also reached the RAM guard immediately
after finishing the two top-k 5 repeats and starting the candidate.

Ollama's dual-residency smoke reported estimated runner sizes of 2,330,848,131 bytes
for Llama and 389,053,152 bytes for Nomic, with zero VRAM usage. The server log
recorded a 224 MiB CPU KV buffer for Llama. The run logged host-wide memory and the
guarded worker PID. It did not record historical per-process working sets, so the
drop cannot be assigned to a process or attributed to a leak. The two reports and
the interrupted candidate agree on model digests, golden-set hash, pinned index
fingerprint, seed and shared settings.

**Proposed for review.** Require at least 4.5 GiB of available physical RAM at
every five-second sample for 30 seconds immediately before launching each guarded
candidate repeat. The failed attempt lost about 2.94 GiB, and 4.5 GiB leaves about
1.56 GiB after an equivalent drop. This is a starting margin, not a guarantee.
Keep the existing runtime stop conditions and both model runners' residency policy.
Keep top-k 6, seed 3083, 2,048-token context, all clean and typo cases, the golden set,
retrieval thresholds and release policy. Use the saved baseline reports and pinned
Chroma collections. Write every attempt to fresh results and trace directories.
The proposal changes only when a repeat may start. It needs no restart, application
shutdown, Windows configuration change or model change.

Read-only check on 28 November 2026 at 03:22 PKT yielded 4,735.1–5,025.7 MiB of
available physical RAM across seven samples. The isolated endpoint reported zero
resident models. This check used the commands below and is only an idle observation.

```powershell
$memory = 1..7 | ForEach-Object {
    if ($_ -gt 1) { Start-Sleep -Seconds 5 }
    $os = Get-CimInstance Win32_OperatingSystem
    [pscustomobject]@{
        At = (Get-Date).ToString('o')
        PhysicalMiB = [math]::Round($os.FreePhysicalMemory / 1024, 1)
        VirtualMiB = [math]::Round($os.FreeVirtualMemory / 1024, 1)
    }
}
$memory | ConvertTo-Json
$models = @((Invoke-RestMethod 'http://127.0.0.1:11435/api/ps' -TimeoutSec 3).models)
"Resident models=$($models.Count)"
```

After review, apply the admission check immediately before the existing guard.
For subsequent repeats, use a fresh name, set the matching repeat number, and
allow the isolated model runners to unload between repeats. If the admission
check fails or the runtime guard trips, keep the partial evidence and stop the attempt.

```powershell
& {
$ErrorActionPreference = 'Stop'
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$dir = 'eval/results/a03-ollama-isolated'
$env:PYTHONPATH = (Resolve-Path '.venv/a03-engine').Path + ';' + (Resolve-Path api).Path
$name = 'candidate-k6-headroom-r1-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
1..7 | ForEach-Object {
    if ($_ -gt 1) { Start-Sleep -Seconds 5 }
    $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
    if ($os.FreePhysicalMemory -lt 4718592) {
        throw 'Startup refused. Available physical RAM is below 4.5 GiB.'
    }
    [pscustomobject]@{At=(Get-Date).ToString('o'); PhysicalKiB=$os.FreePhysicalMemory}
} | Export-Csv -NoTypeInformation -NoClobber -Path "$dir/$name-admission.csv"
& $py -m scripts.a03_windows_guard --samples "$dir/$name-resources.jsonl" --output "$dir/$name-stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --num-ctx 2048 --scratch '.venv/a03-isolated-model-eval-dual' --baseline-results "$dir/evaluation-dual" --results "$dir/$name" --traces "traces/a03-ollama-isolated-$name" --top-k 6 --runs 1 --first-repeat 1 --seed 3083
$rc = $LASTEXITCODE
if ($rc -eq 75) {
    $env:OLLAMA_HOST = '127.0.0.1:11435'
    ollama stop llama3.2:3b
    ollama stop nomic-embed-text
}
"Candidate exit=$rc"
}
```

**Status.** Baseline measurements are verified and remain partial pending human
review. The interrupted candidate and its genuine gate rejection are preserved.
Candidate acceptance is pending review of this proposal and a full guarded run.
Golden-set authorship, human question and faithfulness reviews, and live Kubernetes
acceptance remain pending. No inference or candidate retry was started.

Existing evidence SHA-256 values at review time

| File under eval/results/a03-ollama-isolated | SHA-256 |
|---|---|
| evaluation-dual/k5-repeat-1.json | 10a8a5c91202b308ff14aced45489b0a6045e27510ceac5734079bb748237f98 |
| evaluation-dual/k5-repeat-2.json | 4964e1d409865b9ec40118d84098e44ef9c77c26ad2eb18fdad6649fcbf809b2 |
| evaluation-dual/k5-repeat-delta.json | a1aff54d5727dcb5d97fb19499b32e9ad62a5a15fb7677dd00c439baf26dd306 |
| candidate-k6-repeat1/aborted-candidate.json | 5c34eff033fd02ed3690931302d6e8e9396a6f4ef0533a826c1cf3c23a8e330f |
| candidate-k6-repeat1/gate-interruption.json | d55a1a31caed53dd76ce22e0e6ea5ec5a04199b5e1d2a12a0a9ead228bf4a22e |
| candidate-k6-repeat1-resources.jsonl | e0a6490943f8ea88abd7067e2177791a539a8f63a024242046f81bdf3f481bfb |

Human input remains in [the golden-set worksheet](docs/A03-GOLDEN-REVIEW.md) and [the model-answer worksheet](docs/A03-ANSWER-REVIEW.md).


### Implemented admission check and retry status

The approved Windows candidate preflight now runs inside the per-repeat loop in
`scripts/a03_ollama_windows.py`. It requires 4,831,838,208 bytes of available
physical RAM (4.5 GiB) for at least 30 seconds, sampling every five seconds on
a monotonic clock. The last sample must also meet the threshold. A gap longer
than six seconds, a memory-reading failure, or a below-threshold sample refuses
admission. Each attempt writes UTC timestamps, readings, elapsed time and the
outcome to a new `k{top_k}-repeat-{attempt}-preflight.jsonl` in its results
directory. A refusal exits 75 before the evaluator starts. Candidate-only
admission preserves the existing baseline path and the 768 MiB runtime guard.

A live, standalone preflight at 03:32 PKT refused immediately with exit 75.
Windows reported 3,013,079,040 bytes available against the required 4,831,838,208.
The raw check is `.venv/a03-preflight-idle-20261127T223217876601Z.jsonl`.
This check launched no candidate, model inference or service restart.

The targeted pytest run passed 12 tests, including six new preflight cases.
A simulated clock covered a successful 30-second window, insufficient memory at
startup, a mid-window drop, a drop at the final sample, a sampling gap, and an
API error with timestamped evidence and overwrite protection. Ruff, mypy and
`git diff --check` passed.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$tmp = '.venv/pt-preflight-' + [guid]::NewGuid().ToString('N').Substring(0,8)
& $py -m pytest eval/test_a03_windows_preflight.py eval/test_a03.py -q -p no:cacheprovider --basetemp $tmp
& $py -m ruff check scripts/a03_windows_preflight.py scripts/a03_ollama_windows.py scripts/a03_windows_guard.py eval/test_a03_windows_preflight.py
$env:MYPYPATH = (Resolve-Path api).Path
& $py -m mypy --explicit-package-bases --ignore-missing-imports --follow-imports=silent --cache-dir .venv/mypy-a03-preflight scripts/a03_windows_preflight.py scripts/a03_ollama_windows.py eval/test_a03_windows_preflight.py
git diff --check
```

Use the existing guarded candidate command after retry approval. The runner now
performs admission itself, so the earlier manual sampling wrapper is historical.
Use a fresh results and traces name per attempt.

```powershell
$dir = 'eval/results/a03-ollama-isolated'
$env:PYTHONPATH = (Resolve-Path '.venv/a03-engine').Path + ';' + (Resolve-Path api).Path
$name = 'candidate-k6-headroom-r1-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
& $py -m scripts.a03_windows_guard --samples "$dir/$name-resources.jsonl" --output "$dir/$name-stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --num-ctx 2048 --scratch '.venv/a03-isolated-model-eval-dual' --baseline-results "$dir/evaluation-dual" --results "$dir/$name" --traces "traces/a03-ollama-isolated-$name" --top-k 6 --runs 1 --first-repeat 1 --seed 3083
```

All six saved baseline and interrupted-candidate artifacts still match their
review-time SHA-256 values. No candidate evaluation was launched. Human authorship,
human review and live Kubernetes acceptance remain pending.


### 28 November 2026 PKT ? Retry admission blocked

At 03:36 PKT the initial check measured 2,309,124,096 bytes of available physical RAM (2.15 GiB). The required starting level was 4,831,838,208 bytes (4.5 GiB). The retry stopped at the initial check. The 30-second preflight, candidate evaluation and release gate were not started. The previous measured baseline and interrupted-candidate evidence remain available.

The initial check ran this command.

~~~powershell
& .\.venv\Scripts\python.exe -c "import json; from scripts.a03_windows_guard import sample; print(json.dumps(sample()))"
~~~

[Raw admission reading and outcome](eval/results/a03-ollama-isolated/candidate-k6-admission-blocked-20261128T033643PKT.json).


## Master plan checkpoint

Reconciled both handouts with the master plan. The A03 Part B agreement check is conditional on using an LLM judge. The existing human-only faithfulness workflow remains applicable. A03 Part A checks document quality, completeness, recency and uniqueness. The planted instruction is tested at retrieval time under Part D. The published A02 handout records an 8 November 2026 deadline. Any submission extension remains an instructor decision.

Verified the six preserved A03 hashes. Captured SHA-256 for the retained local A02 evidence, A02 PDF and admission record in eval/results/master-checkpoint-sha256.txt. The A02 and admission entries establish a current checkpoint where no prior checksum was recorded. Docker still reports the missing Docker Desktop engine pipe, kubectl has no current context, and the memory reading was 2.48 GiB. The master plan explicitly pauses candidate retries. Continue with portable local tooling and independent evidence.


### Master execution results

- A02 infrastructure is BLOCKED. The new portable build/scan helper completed its Windows engine probe and stopped before building, exit 2. Docker reported the missing Docker Desktop named pipe. kubectl reported no current context. Added Linux procedures and a read-only cluster collector in docs/A02-VERIFICATION.md. Workflow contract tests checked triggers and test/build/scan/deploy dependencies from existing YAML.
- A03 real embedding ingestion PASS locally. The guarded Batch A / unchanged rerun / Batch B sequence embedded 12 / 0 / 8 chunks. Batch B quarantined five inputs, replaced equipment and removed poster. Restore re-embedded one equipment chunk. Direct Chroma get verified the source text and version, with one equipment chunk and zero poster chunks.
- A03 real retrieval drift PARTIAL. 19 matched answerable queries had 1.0 recall@3, recall@5, MRR and nDCG@5 both before and after Batch B. The full model generation rerun remains pending. The preserved printing trace supports the Part D root-cause write-up.
- Captured a local mechanical checker run (166 passes, 3 warnings, no failures). Targeted pytest passed 51 tests. The tests cover the A02 helper, Trivy classification, workflow contracts, A03 preflight and runtime guard fixtures, and evaluator regressions.
- No full model evaluation or candidate retry was launched. The initial admission memory sample was 2.48 GiB and the plan requires later explicit approval. Human authorship/review and live Kubernetes acceptance remain pending. No GitHub changes were made.
- The previous A02/A03 PDFs and evidence were retained. The A03 follow-up PDF has seven rendered and visually inspected pages and includes the latest local measurements.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$tmp = '.venv/pt-master-final-' + [guid]::NewGuid().ToString('N').Substring(0,8)
& $py -m pytest eval/test_a02_acceptance.py eval/test_a03_windows_guard.py eval/test_a03_windows_preflight.py eval/test_a03.py eval/test_run_eval.py -q -p no:cacheprovider --basetemp $tmp
& $py -m ruff check scripts/a02_acceptance.py scripts/a03_report.py scripts/a03_retrieval_drift.py eval/test_a02_acceptance.py eval/test_a03_windows_guard.py
$env:MYPYPATH = (Resolve-Path api).Path
& $py -m mypy --explicit-package-bases --ignore-missing-imports --follow-imports=silent --cache-dir .venv/mypy-master scripts/a02_acceptance.py scripts/a03_report.py scripts/a03_retrieval_drift.py
& $py -B scripts/check_submission.py
& $py -m scripts.a03_report --results eval/results/a03-windows-verified --model-evidence eval/results/a03-ollama-isolated --ingestion-evidence eval/results/master-a03-ingest-20261128-035104 --output output/pdf/RAHBAR-A03-verification-with-model-evidence.pdf
git diff --check
```

[Requirements and human input checkpoint](docs/ASSIGNMENT-ACCEPTANCE.md).
[A02 Windows engine probe](eval/results/master-a02-20261128-035046-build/).
[A03 raw guarded run](eval/results/master-a03-ingest-20261128-035104/).
[Raw submission checker](eval/results/master-submission-check.txt).


### Final local evidence reconciliation

- Post-Batch-B generation BLOCKED before launch at 2,108,407,808 available physical bytes. The real post-Batch-B retrieval measurements are retained. Faithfulness on new Batch B responses awaits the real generation run and human review.
- A03 coverage PASS locally. On the same 40 queries and unchanged thresholds, adding only the six synthetic questions raised coverage from 24 to 35 of 40. With poster withdrawn, the preserved final result is 34 of 40. The isolated change closes 11 of 12 originally uncovered queries and records all remaining gaps.
- Trace audit PASS locally. Matched all 50 real baseline responses and verified 40 prompt hashes/seeds. Saved the p95 stage and cache/abstention window summaries. Live trace and guardrail acceptance remains separate.
- Read both handout requirement mappings again against the current outputs. The A02 live deployment and GitHub requirements, A03 top-k 6 qualification, full post-Batch-B evaluation, Kubernetes verification and human inputs remain open. The A03 submission draft now has eight rendered and visually inspected pages. The cluster screenshot appendix remains pending.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
& $py -c "from scripts.a03_windows_guard import sample; print(sample())"
& $py -m scripts.a03_evidence_analysis --out eval/results/a03-final-analysis-20261128-041441
$tmp='.venv/pt-a03-analysis-' + [guid]::NewGuid().ToString('N').Substring(0,8)
& $py -m pytest eval/test_a03_evidence_analysis.py -q -p no:cacheprovider --basetemp $tmp
& $py -m ruff check scripts/a03_evidence_analysis.py scripts/a03_report.py eval/test_a03_evidence_analysis.py
& $py -m mypy --explicit-package-bases --ignore-missing-imports --follow-imports=silent --cache-dir .venv/mypy-master scripts/a03_evidence_analysis.py scripts/a03_report.py eval/test_a03_evidence_analysis.py
& $py -m scripts.a03_report --results eval/results/a03-windows-verified --model-evidence eval/results/a03-ollama-isolated --ingestion-evidence eval/results/master-a03-ingest-20261128-035104 --analysis-evidence eval/results/a03-final-analysis-20261128-041441 --output output/pdf/RAHBAR-A03-submission-draft-with-evidence.pdf
```

Two focused tests, Ruff and mypy passed. Commands that create evidence must use new output paths if repeated. [Acceptance and bundled human checkpoint](docs/ASSIGNMENT-ACCEPTANCE.md).


### Consolidated human completion checkpoint

Prepared [HUMAN-COMPLETION-PACKAGE.md](HUMAN-COMPLETION-PACKAGE.md) and linked it from the acceptance matrix. It contains eight original-question blanks tied to Batch A sources, eight synthetic review rows, eight real baseline answers and trace IDs, eight future post-Batch-B label rows, return formats, and the actual group and approval confirmations. The package describes the required future evidence without recording any human decisions.

Read-only checks verified all 28 local references, the eight blank rows per worksheet, and the eight answer hashes and citation lists against each saved baseline repeat. The golden audit still shows zero accepted human-authored and zero reviewed synthetic entries. All 210 preserved report and evidence files matched their pre-task SHA-256 checksums. No model evaluation, candidate retry, cluster action, report regeneration or evidence mutation was started.


### AI-assisted answer drafts

Drafted natural-language answers and review suggestions in [A03-AI-ASSISTED-ANSWER-DRAFTS.md](docs/A03-AI-ASSISTED-ANSWER-DRAFTS.md). The human package contains a link. Human decision fields and the golden sets were not edited. Post-Batch-B review stays pending. Verified the supporting file links. 209 of the 210 previously sampled report and evidence files matched their saved hashes. The sole change was in the live Ollama stderr log, which this task did not write.


### Local submission bundle validation

Built [the local submission draft](output/submission/RAHBAR-local-submission-draft.zip) from permitted tracked and working-tree files. It contains 430 files and a per-file checksum manifest. The ZIP SHA-256 is 565d7aaea9d843c4f5ad2d90b79cbeedc0ee690d518fbbb6b6c65072f8324ef7. Verified every archived file after clean extraction. The checkout and its raw evidence remain the authoritative copies.

Ran python -B scripts/check_submission.py from the clean extraction. The [final transcript](output/submission/final-package-validation.txt) records 161 passes, 2 warnings and 0 failures. An initial extraction under .venv was ignored by the checker. The second exposed a quoted starter marker in a saved test transcript. The final archive leaves that transcript in the checkout and passes from a clean directory. The two warnings are the expected absence of Git history in a source ZIP and the existing static readiness heuristic.

At 17:22 PKT available physical RAM was about 1.92 GiB and kubectl had no active context. Candidate retry, full generation, live validation, and publication did not run. The human completion package has no returned decisions. Submission requirements that depend on those inputs are still open.

## New laptop handoff

The [laptop handoff guide](docs/LAPTOP-HANDOFF.md) describes how to clone the local
`a02-a03-handoff` Git bundle and restore the separate Chroma checkpoint.
The committed handoff includes both fixed-seed baseline reports and the stopped
candidate attempt. The checkpoint, virtual environment, Ollama model storage,
assignment handouts and local archives are outside the committed handoff.
The complete candidate retry, post-Batch-B generation and faithfulness run,
human approvals and live GitHub Actions and Kubernetes acceptance remain open.
