# A03 Windows verification

The [isolated model results](#isolated-model-results) are the latest checkpoint. The initial status matrix below records the earlier lexical run.

The original Assignment 03 PDF is authoritative. The supplied text copy and the
[RAGOps paper](https://arxiv.org/html/2506.03401v1) inform the implementation. The
evidence has separate boundaries for native Chroma, the built-in stub, Ollama and Kubernetes.

| Requirement | Status | Evidence or remaining work |
|---|---|---|
| A1 quality, completeness, recency and uniqueness | PARTIAL | Real extraction, SHA-256 checks, version validation and quarantine passed against Batch A/B. Semantic duplicate detection was exercised with lexical vectors. The Ollama duplicate check needs the embedding model. |
| A2 incremental publication and archive restore | PASS locally | Native Chroma 1.0.12 staged an index, reused unchanged vectors, published document-scoped changes, checked deletion counts and restored the archived equipment policy. |
| B1 golden corpus | PARTIAL | 25 synthetic items in `eval/golden.jsonl`: 15 ordinary, 5 hard, 5 unanswerable. All 20 answerable records have document and page labels. Eight group-authored items and eight human reviews remain pending. |
| B2 through B5 model evaluation | BLOCKED | Ollama's inventory is empty. The two attempted evaluator runs recorded their blocker and contain no model scores. Genuine faithfulness review requires actual generated answers. |
| C1 through C3 release | PARTIAL | A versioned shadow with matching content was created in native Chroma. Policy checks cover all three levels. Actual incomplete runs were rejected. Both model-qualified release decisions and rollout/undo remain pending. |
| D1 through D4 traces | PASS locally | A real Chroma retrieved the planted instruction. The guard excluded it from the exact captured Ollama prompt. Trace lookup and time-window aggregation worked. Ollama returned a provider error for the missing generation model. |
| D5 trace-only root cause | PARTIAL | A lexical no-context query abstained at the relevance floor. A separate trace shows generation fallback after the injected chunk was excluded. Part B model-backed root cause remains pending. |
| E1, E2 and E4 coverage | PASS locally | Token-frequency cosine on 40 synthetic queries, with six new golden items. Coverage at similarity 0.40 rose from 60% to 85%. The minimum coverage gate is 85%. |
| E3 Batch B model drift | PARTIAL | Matched-label lexical retrieval comparison is recorded. Model-backed Batch A/B comparison remains pending. |
| F1 through F5 Kubernetes | BLOCKED | The overlay, Jobs, PVCs, NetworkPolicies and initial resources are schema-checked. Docker and the Kubernetes API are unavailable, so runtime and measured resource evidence remain pending. |
| G submission report | PARTIAL | Local verification report, runbooks and results are available. Cluster screenshots, model results, names/roll numbers and genuine contribution details remain to be supplied. |

## Windows recipes

Run from the root of `rahbar-fresh`. The optional full Chroma wheel is isolated from
the A02 thin client. On this laptop the full download timed out twice, so the wheel was
retrieved as ranged responses and checked against PyPI's SHA-256 before installing it
into the repository-local target.

```powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install --no-deps --target .venv/a03-engine "chromadb==1.0.12"
$env:PYTHONPATH = (Resolve-Path .venv/a03-engine).Path + ';' + (Resolve-Path api).Path
$run = Get-Date -Format yyyyMMdd-HHmmss
& $py -m scripts.a03_local --scratch ".venv/a03-$run" --results "eval/results/a03-$run" --traces "traces/a03-$run"
```

This performs Batch A, the identical rerun, Batch B, shadow copy, native-Chroma retrieval,
synthetic API and trace diagnostics, an Ollama loopback request, and archive restore.
It expects Ollama at loopback for the inventory step. The test corpus is synthetic and
lexical collection names begin with `audit-`. The model suite rejects stub responses.
The duplicate check uses up to 4,800 characters, sampling both ends. The initial
similarity threshold (0.94) targets near-copies and needs calibration on model embeddings.
Rejected files are moved from internal staging to quarantine. The source upload stays
read-only. A missing file has no bytes to move.

```powershell
& $py -m eval.a03 golden-audit --golden eval/golden.jsonl --output "eval/results/a03-$run/golden-audit.json"
& $py -m eval.a03 coverage --queries eval/a03-data/queries.json --golden eval/golden.jsonl --updated eval/a03-data/golden-updated.jsonl --threshold 0.40 --min-coverage 0.85 --output "eval/results/a03-$run/coverage.json"
& $py -m eval.a03 trace "traces/a03-$run" --id '<trace-id>'
& $py -m eval.a03 trace "traces/a03-$run" --start '2026-11-27T00:00:00Z' --until '2026-11-29T00:00:00Z'
```

The golden audit exits nonzero until author and review requirements are satisfied.
For a group-written row, use `author_type: human` and `author` with the
actual writer. For a synthetic row after a person has reviewed it against the document,
use `reviewed_by` and `review_note`. Preserve the synthetic origin.
Coverage uses lexical overlap with labeled questions. The 0.40 threshold lets questions
match with a substantial minority of shared words. It can miss valid rephrasings and
overstate similarity between questions with common vocabulary.

## Canonical model evaluation

Set `RAGOPS_TRACE_DIR`, `RAGOPS_GENERATION_SEED=3083` and
`CACHE_ENABLED=false` for both API instances. Use Ollama and a model-backed named A03
collection from the appropriate batch. The Kubernetes runbook prepares matching immutable
baseline and shadow collections. Without `--lexical`, the writer uses the configured
Ollama embedding model for duplicate checks and chunks. Use the same two model digests for
both API instances and evaluation runs.

```powershell
& $py -m eval.a03 evaluate --api http://127.0.0.1:8000 --ollama http://127.0.0.1:11434 --traces traces/local-full --golden eval/golden.jsonl --pairs eval/a03-data/embedding-pairs.json --top-k 5 --runs 2 --output-dir eval/results
```

The suite uses first-pass and repeated embeddings, 15 paraphrase and 15 unrelated pairs,
clean and typo retrieval, ranking metrics, citation and abstention scores, and latency.
It writes two runs and per-metric repeat deltas with one seed. Model kernels and warm/cold
latency can still vary. Use `python -m eval.a03 review` to bind human labels to the
saved answers and citations. Use `python -m eval.a03 gate` for each reviewed pair.
The cluster Job checks both. Policy is in `k8s/overlays/a03/policy.json`. The initial
rules cap ranking regression at five percentage points, constrain citation/abstention,
require 85% faithfulness and cap p95 latency at 120 seconds. Calibration is pending.

## Evidence

- [Windows results](../eval/results/a03-windows-verified/) and [synthetic trace records](../traces/a03-windows-verified/).
- [Kubernetes build, ingest, evaluation, release and rollback](../k8s/README.md).
- [Six-page Windows verification report](../output/pdf/RAHBAR-A03-windows-verification-2026-11-28.pdf).
- [A02 local evidence and outstanding acceptance](A02-VERIFICATION.md).
- Full trace prompts stay on a private volume. The API's stdout trace projection omits raw queries and prompt text.



## Ollama and golden-set follow-up

On 28 November 2026 PKT the Windows user setting contained `D:\OllamaModels`,
with about 113 GiB free. The startup log showed that the active Ollama service was
still writing to its C: model directory. After that discrepancy was verified, the
embedding pull was cancelled and the generation pull did not start. Neither model
appeared in the subsequent inventory. Available RAM was about 2.4 GiB out of 15.8 GiB
visible, so model performance and peak memory remain unmeasured. The public package
sizes are 274 MB and 2.0 GB. [Embedding model](https://ollama.com/library/nomic-embed-text) · [Generation model](https://ollama.com/library/llama3.2)

The pending [human worksheet](A03-GOLDEN-REVIEW.md) contains eight source-based
drafts and an eight-item synthetic review form. The draft questions retain synthetic
authorship. No rows have been added to the golden set.

Given an authorized local Ollama endpoint serving both models, the Windows runner uses
native Chroma and an ephemeral loopback API port. It collects two full runs per top-k
setting with seed 3083, preserves raw output, and evaluates the policy against each paired
repeat. The automatic results stay partial pending genuine answer-faithfulness reviews.
The example chooses new evidence directories to preserve previous runs.

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:PYTHONPATH = (Resolve-Path .venv/a03-engine).Path + ';' + (Resolve-Path api).Path
$run = Get-Date -Format yyyyMMdd-HHmmss
& $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11434 --scratch ".venv/a03-model-$run" --results "eval/results/a03-model-$run" --traces "traces/a03-model-$run" --top-k 5 6 1 --runs 2 --seed 3083
```

[Model preflight artifacts](../eval/results/a03-ollama-windows/).


## Isolated model results

The follow-up Ollama instance runs on **127.0.0.1:11435** with model storage
at **D:\OllamaModels**. The two requested models installed and responded
successfully, including a 768-dimensional Nomic embedding and Llama's requested
structured JSON. The existing listener on port 11434 kept its original PID and
empty inventory. [Binding](../eval/results/a03-ollama-isolated/dual-server-binding.json) ·
[Model verification](../eval/results/a03-ollama-isolated/model-smoke.json).

The two baseline repeats used seed 3083, top k 5, a 2,048-token context and the
same model digests and immutable Chroma index. Each ran 25 clean questions through
the actual loopback API and 25 noisy queries through actual retrieval.

| Observed metric | Baseline repeat 1 | Baseline repeat 2 |
|---|---:|---:|
| Embedding cosine gap | 0.37254 | 0.37254 |
| Maximum repeated-embedding difference | 0 | 0 |
| Clean recall@5 | 1.00 | 1.00 |
| Typo recall@5 | 1.00 | 1.00 |
| Typo MRR | 0.975 | 0.975 |
| Citation validity | 1.00 | 1.00 |
| Abstention correctness | 5/5 | 5/5 |
| Answer rate for answerable cases | 19/20 | 19/20 |
| Request p95 | 23.64 s | 24.71 s |
| Human faithfulness | Pending | Pending |

Both reports are **PARTIAL**. [Repeat 1](../eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-1.json) ·
[Repeat 2](../eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-2.json) ·
[Repeat deltas](../eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-delta.json).

The top-k 6 retry was interrupted after 17 clean requests when the guard observed
about 470 MiB of physical memory available. The gate returned **FAIL** and exit
code 1 on that incomplete candidate. Candidate quality acceptance and the top-k 1
experiment remain blocked. The current golden set also needs genuine group-written
questions and human reviews. [Interruption](../eval/results/a03-ollama-isolated/candidate-k6-repeat1/aborted-candidate.json) ·
[Gate decision](../eval/results/a03-ollama-isolated/candidate-k6-repeat1/gate-interruption.json) ·
[Human answer worksheet](A03-ANSWER-REVIEW.md).

The commands, sample thresholds and stop details are in the
[progress log](../CODEX_ASSIGNMENT_PROGRESS.md#28-november-2026-pkt--authorized-isolated-ollama-run).
Kubernetes acceptance remains blocked.


## Candidate memory review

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

The [progress log](../CODEX_ASSIGNMENT_PROGRESS.md) records evidence checksums. [Golden-set worksheet](A03-GOLDEN-REVIEW.md) · [Model-answer worksheet](A03-ANSWER-REVIEW.md).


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

[Raw admission reading and outcome](../eval/results/a03-ollama-isolated/candidate-k6-admission-blocked-20261128T033643PKT.json).


## Master plan follow-up using real embeddings

[Run outputs and memory samples](../eval/results/master-a03-ingest-20261128-035104/).
Nomic on loopback 11435 embedded 12 chunks for Batch A. The identical rerun embedded
zero. Batch B quarantined five files, including two exact copies and one near duplicate
at the existing 0.94 threshold. It replaced equipment and left zero active poster
chunks. The archive restore published one equipment chunk as version 2026-11.
A direct Chroma lookup verified the original five-business-day text, exactly one
active equipment chunk, and zero active poster chunks.

The Windows run used the following commands, with a fresh run path and Chroma database.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$env:PYTHONPATH = (Resolve-Path '.venv/a03-engine').Path
$env:OLLAMA_URL = 'http://127.0.0.1:11435'
$env:ANONYMIZED_TELEMETRY = 'False'
$env:CHROMA_COLLECTION = 'a03-master-ingest'
$run = 'eval/results/master-a03-ingest-20261128-035104'
$db = '.venv/a03-master-ingest-035104'
foreach ($stage in @('a-first','a-repeat','b-first')) {
    $batch = if ($stage -eq 'b-first') {'batch-b'} else {'batch-a'}
    & $py -m scripts.a03_windows_guard --samples "$run/$stage-memory.jsonl" --output "$run/$stage-output.txt" -- $py -m indexer.pipeline.ragops --manifest "eval/a03-data/$batch.json" --incoming "eval/a03-data/$batch" --state "$run/lake" --local-chroma $db
    if ($LASTEXITCODE -ne 0) {exit $LASTEXITCODE}
}
```

The restore staged the archived equipment row using `archived_input`, preserved the
original bytes, and added it to the Batch B manifest as version 2026-11. The exact
staged manifest and source bytes are under the historical run directory.

```powershell
& $py -m scripts.a03_windows_guard --samples "$run/restore-memory.jsonl" --output "$run/restore-output.txt" -- $py -m indexer.pipeline.ragops --manifest "$run/restore-manifest.json" --incoming "$run/restore-incoming" --state "$run/lake" --local-chroma $db
$env:PYTHONPATH = (Resolve-Path '.venv/a03-engine').Path + ';' + (Resolve-Path api).Path
$a = (Get-Content "$run/lake/reports/20261127T225109992967Z-134e610b.json" -Raw | ConvertFrom-Json).collection
$b = (Get-Content "$run/lake/reports/20261127T225159667594Z-a51dc76d.json" -Raw | ConvertFrom-Json).collection
& $py -m scripts.a03_windows_guard --samples "$run/drift-memory.jsonl" --output "$run/drift-output.txt" -- $py -m scripts.a03_retrieval_drift --chroma $db --before $a --after $b --out "$run/retrieval-drift.json"
& $py -m eval.a03 trace traces/a03-ollama-isolated-dual --id 75cc9c02662547aeb917624fc1e09d09
```

Both snapshots measured 1.0 on recall@3, recall@5, MRR and nDCG@5 for the 19
matched answerable questions. The comparison isolates the retrieval component. Full
post-Batch-B generation and human faithfulness are still pending. The model trace for
the double-sided-printing question retrieved the correct page at 0.666833, above the
0.60 relevance floor. Its refusal reason was low confidence under the configured
medium minimum. The trace records no infrastructure fallback.

The original lexical/stub report is preserved. The [seven-page updated report](../output/pdf/RAHBAR-A03-verification-with-model-evidence.pdf)
adds these measurements, both real baselines and the candidate interruption.
See the [acceptance matrix and bundled human input](ASSIGNMENT-ACCEPTANCE.md).


## Coverage isolation and model trace reconciliation

The [saved coverage gate](../eval/results/a03-windows-verified/coverage-closure.json)
already used all 40 queries. The new analysis verifies the input hashes and isolates
the six added labels from the unrelated poster withdrawal. It preserves the original
queries, golden files, lexical cosine threshold 0.40, and minimum coverage 0.85.

| Golden-set state | Covered | Coverage |
|---|---:|---:|
| Original, preserved measurement | 24/40 | 60% |
| Six additions only | 35/40 | 87.5% |
| Six additions plus poster withdrawal, preserved measurement | 34/40 | 85% |

The six synthetic labels cover accessibility, compost, 3D printer repair, lightning
alerts, parcel lockers, and language exchange. They close 11 of 12 initially uncovered
queries. The remaining captioning paraphrase lacks enough lexical overlap. Four other
existing-policy paraphrases remain below threshold, and the poster question becomes
uncovered after policy withdrawal. The row-level report lists each nearest question,
score, topic, gap and source-labeled addition. No human review state was changed.
[Coverage ablation](../eval/results/a03-final-analysis-20261128-041441/coverage-ablation.json).

The model trace audit matched 25 clean responses per fixed-seed baseline repeat,
including the pinned collection fingerprint, and verified 20 exact prompt hashes and
seeds per repeat. Both windows recorded top-1 bins of 10 at or above 0.80, 10 between
0.60 and 0.80, and 5 between 0.40 and 0.60. Abstention was 6/25 each, including the
answerable low-confidence refusal. Both repeats recorded 25 cache skips under the
evaluation configuration and zero flagged injections. This baseline window does not
measure cache effectiveness or injection protection. Those have separate cluster and
Batch B evidence requirements. Trace-total p95 was 23,628.2 and 24,702.4 ms.
[Per-stage p95 and trace audit](../eval/results/a03-final-analysis-20261128-041441/model-trace-audit.json).

### Post-Batch-B generation admission

The physical memory check measured 1.96 GiB available. The run stopped before
launch. The existing real 19-question retrieval comparison remains the current
post-Batch-B measurement. The full Part B suite needs a safe host that can run both
models. Once available, use a fresh staging location and results name, the real
Batch B manifest and version-aware questions, then have the human reviewer assess
the new responses against their own traces. The candidate remains a distinct,
approval-gated experiment.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
& $py -c "from scripts.a03_windows_guard import sample; print(sample())"
$env:PYTHONPATH = (Resolve-Path '.venv/a03-engine').Path + ';' + (Resolve-Path api).Path
$run = Get-Date -Format yyyyMMdd-HHmmss
$root = "eval/results/a03-batch-b-$run"
New-Item -ItemType Directory -Path $root -ErrorAction Stop | Out-Null
& $py -c "from pathlib import Path; from scripts.a03_windows_preflight import candidate_preflight; raise SystemExit(0 if candidate_preflight(Path('$root/preflight.jsonl')) else 75)"
if ($LASTEXITCODE -ne 0) { throw 'Post-Batch-B evaluation refused before launch' }
& $py -m scripts.a03_windows_guard --samples "$root/resources.jsonl" --output "$root/stdout.txt" -- $py -m scripts.a03_ollama_windows --ollama http://127.0.0.1:11435 --num-ctx 2048 --scratch ".venv/a03-batch-b-$run" --results "$root/evaluation" --traces "traces/a03-batch-b-$run" --batch batch-b --golden eval/a03-data/batch-b-questions.jsonl --top-k 5 --runs 2 --seed 3083
```

[Admission evidence](../eval/results/a03-final-analysis-20261128-041441/post-batch-b-admission.json).
[Eight-page submission draft](../output/pdf/RAHBAR-A03-submission-draft-with-evidence.pdf).
