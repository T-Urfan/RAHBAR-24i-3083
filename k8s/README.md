# A03 Kubernetes runbook

Use a disposable single-node Kubernetes cluster with a NetworkPolicy-enforcing CNI, a default
StorageClass, metrics-server, and enough CPU/RAM for the A02 workloads plus the candidate and Jobs.
The example assumes a preprovisioned Minikube profile named `rahbar-a03` and an
authorized Docker engine. The RWO PVCs are suitable for this single-node setup. Multi-node
clusters need storage that supports simultaneous cross-node mounts for traces and results.
The cluster must reach an Ollama server already serving the two model tags in the ConfigMap.
Validate the URL from a pod. Use an authorized LAN or in-cluster address for remote clusters.
Keep the A02 demo cluster separate. Applying an overlay does not prune old resources.

## Build, load and apply

```
docker build -t rahbar-api:dev api
docker build -t rahbar-ui:dev ui
docker build -f indexer/Dockerfile -t rahbar-indexer:dev .
docker build -f eval/Dockerfile.a03 -t rahbar-eval:a03 .
for image in rahbar-api:dev rahbar-ui:dev rahbar-indexer:dev rahbar-eval:a03; do
  minikube -p rahbar-a03 image load "$image"
done
kubectl --context rahbar-a03 apply -k k8s/overlays/a03
kubectl --context rahbar-a03 -n rahbar get all,pvc,configmap,cronjob,job
kubectl --context rahbar-a03 -n rahbar wait --for=condition=Ready pod/ragops-files --timeout=180s
```

If the cluster uses a registry, pin the same image digest for both API deployments. Ingress setup
is optional for the A03 demonstrations, which use port forwarding. The example below uses a
local POSIX shell for the workload commands and an authorized cluster context.

## A: stage and ingest

The operator helper mounts PVCs and has no access to Chroma. The ingestion Job is the writer.
The unscheduled Job examples use unique names. The same CronJob template can run daily once
you set `spec.suspend: false`. Enabling the CronJob is an explicit action.

```
kubectl --context rahbar-a03 -n rahbar exec ragops-files -- mkdir -p /lake/batch-a
kubectl --context rahbar-a03 -n rahbar cp eval/a03-data/batch-a/. ragops-files:/lake/batch-a
kubectl --context rahbar-a03 -n rahbar cp eval/a03-data/batch-a.json ragops-files:/lake/batch-a/current.json
kubectl --context rahbar-a03 -n rahbar exec ragops-files -- ln -s /lake/batch-a /lake/incoming
kubectl --context rahbar-a03 -n rahbar create job --from=cronjob/ragops-ingest ingest-a-1
kubectl --context rahbar-a03 -n rahbar wait --for=condition=complete job/ingest-a-1 --timeout=900s
kubectl --context rahbar-a03 -n rahbar logs job/ingest-a-1
kubectl --context rahbar-a03 -n rahbar create job --from=cronjob/ragops-ingest ingest-a-2
kubectl --context rahbar-a03 -n rahbar wait --for=condition=complete job/ingest-a-2 --timeout=900s
kubectl --context rahbar-a03 -n rahbar logs job/ingest-a-2
```

Archive the Batch A report and run the Part B Job against Batch A before changing the corpus.
Stage Batch B the same way under `/lake/batch-b`. Publish the staged batch only after
both the manifest and its files have copied successfully. Stage a new symlink and atomically
replace the old link. Do not change batches during a queued or running ingestion.

```
kubectl --context rahbar-a03 -n rahbar exec ragops-files -- mkdir -p /lake/batch-b
kubectl --context rahbar-a03 -n rahbar cp eval/a03-data/batch-b/. ragops-files:/lake/batch-b
kubectl --context rahbar-a03 -n rahbar cp eval/a03-data/batch-b.json ragops-files:/lake/batch-b/current.json
kubectl --context rahbar-a03 -n rahbar exec ragops-files -- ln -s /lake/batch-b /lake/incoming-next
kubectl --context rahbar-a03 -n rahbar exec ragops-files -- mv -T /lake/incoming-next /lake/incoming
kubectl --context rahbar-a03 -n rahbar create job --from=cronjob/ragops-ingest ingest-b-1
kubectl --context rahbar-a03 -n rahbar wait --for=condition=complete job/ingest-b-1 --timeout=900s
kubectl --context rahbar-a03 -n rahbar logs job/ingest-b-1
kubectl --context rahbar-a03 -n rahbar cp ragops-files:/lake/state/reports eval/results/cluster-ingestion
```

## B and C: clone the evaluated index and collect two runs

Set `BASELINE_COLLECTION` to the exact versioned collection from the chosen ingestion
log. Keep one experimental change, TOP_K from 5 to 6. The shadow Job clones the documents and
vectors under a separate name with the same index fingerprint. It uses the ingestion template
and writer lock. Set the two Deployments to the evaluated versioned names, which allows
Deployment rollback to restore the previous collection even after the live alias advances.

```
kubectl --context rahbar-a03 -n rahbar create job --from=cronjob/ragops-ingest shadow-b-1 \
  --dry-run=client -o json |
  python -c 'import json,sys; j=json.load(sys.stdin); c=j["spec"]["template"]["spec"]["containers"][0]; c["args"]=["--state","/lake/state","--shadow-from",sys.argv[1]]; c["env"]=[{"name":"CHROMA_COLLECTION","value":"ragops-candidate"}]; json.dump(j,sys.stdout)' "$BASELINE_COLLECTION" |
  kubectl --context rahbar-a03 -n rahbar apply -f -
kubectl --context rahbar-a03 -n rahbar wait --for=condition=complete job/shadow-b-1 --timeout=900s
kubectl --context rahbar-a03 -n rahbar logs job/shadow-b-1
```

Set `SHADOW_COLLECTION` to the exact versioned name in that log.

```
kubectl --context rahbar-a03 -n rahbar set env deployment/api CHROMA_PINNED_COLLECTION="$BASELINE_COLLECTION" TOP_K=5
kubectl --context rahbar-a03 -n rahbar set env deployment/api-candidate CHROMA_PINNED_COLLECTION="$SHADOW_COLLECTION" TOP_K=6
kubectl --context rahbar-a03 -n rahbar rollout status deployment/api --timeout=300s
kubectl --context rahbar-a03 -n rahbar rollout status deployment/api-candidate --timeout=300s
kubectl --context rahbar-a03 apply -f k8s/eval-job.yaml
kubectl --context rahbar-a03 -n rahbar logs -f job/ragops-eval
kubectl --context rahbar-a03 -n rahbar cp ragops-files:/results/ragops-eval eval/results/ragops-eval
kubectl --context rahbar-a03 -n rahbar cp ragops-files:/traces traces/cluster
```

For later experiments, create unique named Jobs from `cronjob/ragops-eval`. The
default evaluators use the Batch A golden set; supplying `A03_GOLDEN=/data/batch-b-questions.jsonl`
uses the version-aware Batch B set. For a drift comparison on identical queries, compare
the per-ID results for the common queries and call out changed expectations and the deleted
policy separately. A collect Job writes raw scores but exits nonzero until humans have
reviewed the exact generated answers and a replay has passed. The optional daily CronJob
reports fresh metrics and flags unreviewed output. It does not promote a release.

Export each of the four reports. For each report, create a review template, fill at least eight
records by reading the retrieved context in the trace tool, and save only actual reviewed rows.
Keep the reviewer and rationale. The following is one of the four report files.

```
python -m eval.a03 review --report eval/results/ragops-eval/baseline-1.json --output eval/results/ragops-eval/baseline-1-labels.json
python -m eval.a03 review --report eval/results/ragops-eval/baseline-1.json \
  --labels eval/results/ragops-eval/baseline-1-labels.json \
  --output eval/results/ragops-eval/baseline-1-reviewed.json
kubectl --context rahbar-a03 -n rahbar cp eval/results/ragops-eval/. ragops-files:/results/ragops-eval
```

Replay the reviewed raw results under the current policy. Change the ConfigMap threshold
via the overlay and use a new Job name to show the decision change without rebuilding images.
For a genuine negative candidate, use TOP_K=1, then collect and review its own four run
files before deciding. Under the policy a negative result must leave the live Deployment
revision untouched.

```
kubectl --context rahbar-a03 -n rahbar create job --from=cronjob/ragops-eval gate-reviewed-1 \
  --dry-run=client -o json |
  python -c 'import json,sys; j=json.load(sys.stdin); c=j["spec"]["template"]["spec"]["containers"][0]; c["env"] += [{"name":"EVAL_ACTION","value":"gate"},{"name":"REPLAY_RUN","value":"ragops-eval"}]; json.dump(j,sys.stdout)' |
  kubectl --context rahbar-a03 -n rahbar apply -f -
kubectl --context rahbar-a03 -n rahbar logs -f job/gate-reviewed-1
kubectl --context rahbar-a03 -n rahbar cp ragops-files:/results/gate-reviewed-1/gate.json eval/results/gate-reviewed-1.json
python -m scripts.a03_promote --context rahbar-a03 --decision eval/results/gate-reviewed-1.json \
  --policy k8s/overlays/a03/policy.json
```

After an approved gate and an authorized demo rollout, pass `--apply` to that
last command. Capture service traffic and `kubectl rollout status`. In the
disposable exercise, record the previous revision before rollout, and verify rollback
with a new query and its collection and embed digest trace.

```
kubectl --context rahbar-a03 -n rahbar rollout history deployment/api
kubectl --context rahbar-a03 -n rahbar rollout undo deployment/api
kubectl --context rahbar-a03 -n rahbar rollout status deployment/api --timeout=300s
kubectl --context rahbar-a03 -n rahbar port-forward svc/api 8000:8000
```

Use another terminal to send an actual question and read metrics through the port forward.

```
curl -fsS http://127.0.0.1:8000/readyz
curl -fsS http://127.0.0.1:8000/metrics
curl -fsS -H 'Content-Type: application/json' \
  -d '{"question":"How long may a student borrow an equipment kit?"}' http://127.0.0.1:8000/api/ask
kubectl --context rahbar-a03 -n rahbar logs -l app.kubernetes.io/name=api --tail=100
kubectl --context rahbar-a03 -n rahbar cp ragops-files:/traces traces/cluster-after-rollback
kubectl --context rahbar-a03 -n rahbar top pods
```

The stdout trace projection omits raw queries, answers and prompt text. Keep the full
trace PVC private. Export synthetic/sanitized samples only. Measure peaks with
metrics-server while ingestion and evaluation run and tune the declared initial budgets.
A03 intentionally retains its versioned collections for rollback. After documenting
retention requirements and all deployed pins, arrange operator-approved pruning separately.

