# Move the RAHBAR handoff to the new laptop

This handoff uses a local Git bundle. Copy the bundle and the optional Chroma
checkpoint to the other laptop using your preferred transfer method.
The archive retains the existing source history and handoff branch.

## Clone the local bundle

Run from the directory where you copied the bundle.

```powershell
git clone --branch a02-a03-handoff .\RAHBAR-a02-a03-handoff.bundle rahbar-fresh
cd rahbar-fresh
git status --short --branch
git log -1 --oneline
```

The new clone's origin points to the local bundle. If you later authorize GitHub
changes, verify the intended account and remote before changing the origin or
pushing. The handoff branch does not trigger CD by itself. Protected main and
its normal PR approval and CI gates still apply.

## Set up the Windows runtime

Start with Python 3.12, Git and an isolated Ollama endpoint serving the two
models documented in the [A03 guide](A03-VERIFICATION.md). Keep the generation
and embedding digests comparable with the saved baseline. Use the existing
[A02 setup](A02-VERIFICATION.md) to install project dependencies. The A03 guide
describes the optional full Chroma wheel in the isolated `.venv/a03-engine`
target. The bundle does not carry the virtual environment, models, or downloaded
third-party corpus documents.

## Restore the saved Batch A Chroma checkpoint

The optional `RAHBAR-a03-chroma-checkpoint.zip` is a separate transfer
artifact. After creating the virtual environment, extract it at the repository
root of the new clone. The expected restored path is
`.venv/a03-isolated-model-eval-dual/chroma/chroma.sqlite3`. Start from a
fresh clone and only extract when that checkpoint directory is absent.

```powershell
if (Test-Path .venv/a03-isolated-model-eval-dual) { throw 'Checkpoint directory already exists' }
python -m zipfile -e ..\RAHBAR-a03-chroma-checkpoint.zip .
```

Use the [A03 candidate resume recipe](A03-VERIFICATION.md) with the original
baseline reports and restored scratch path. The runner checks the golden SHA,
configuration and collection fingerprint before evaluation. If the golden set
or model digest changes, use new comparable baseline and candidate evidence.
Keep the 4.5 GiB preflight, existing runtime guard, seed and evaluation stages.

## Remaining acceptance

- Complete [the human input package](../HUMAN-COMPLETION-PACKAGE.md), keeping
  synthetic drafts, written questions and actual reviews distinct.
- Run the complete candidate and post-Batch-B model suite when resources and
  the respective approvals permit. Preserve the saved failure as historical
  evidence.
- On an authorized working cluster, follow the [Kubernetes runbook](../k8s/README.md)
  and capture real live evidence. Run GitHub CI/CD for the committed changes
  through the approved development-branch PR.
- Use the [acceptance matrix](ASSIGNMENT-ACCEPTANCE.md) to check the final
  submission against both handouts. The existing A03 PDF is still a draft.
