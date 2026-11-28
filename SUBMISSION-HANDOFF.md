# RAHBAR submission handoff

**Current status — local draft, with acceptance evidence pending.** The working
checkout and preserved raw evidence are the source of truth. This package groups
the source, manifests, reports, and durable local evidence for review.

## A02

- [Setup and operation](README.md), [verification guide](docs/A02-VERIFICATION.md),
  [acceptance matrix](docs/ASSIGNMENT-ACCEPTANCE.md), and
  [local report](output/pdf/RAHBAR-A02-verification-2026-11-28.pdf).
- Local corpus checks, extraction, implementation tests, and manifest validation
  are recorded. Build/Trivy, live Kubernetes, full real-corpus generation, and
  fresh GitHub PR/CD results remain pending.
- The handout calls for the repository URL, a successful CD run, SHA-tagged
  image links, and committed evaluator baseline/results. Capture the genuine
  links and verify submission eligibility before submitting.

## A03

- [Setup and operation](k8s/README.md), [verification guide](docs/A03-VERIFICATION.md),
  [eight-page report](output/pdf/RAHBAR-A03-submission-draft-with-evidence.pdf),
  and [human input package](HUMAN-COMPLETION-PACKAGE.md).
- Real Nomic ingestion, incremental update, archive restore, baseline runs,
  retrieval drift, coverage, and trace evidence are included. The interrupted
  candidate and its actual rejection are included as failed evidence.
- Full post-Batch-B generation, human authorship and review, a complete passing
  gate, and the live cluster screenshot appendix remain pending. The eight-page
  body needs the confirmed participant names, roll numbers and contributions.

## Evidence and release controls

The archive uses paths relative to the repository root. Original handouts, Git
metadata, model weights, virtual environments, private user inputs, downloaded
third-party corpus PDFs, native databases, and live server logs stay outside the
archive. The corpus manifest and fetch script are included. Preserved evidence
in the working checkout was retained. The earlier checker transcript stays in the working checkout
because its quoted starter marker trips the checker when bundled. The archive does not replace the GitHub
repository or the required live demo.

Use the bundled human checkpoint to return one consolidated review. The
[progress log](CODEX_ASSIGNMENT_PROGRESS.md) records the actual commands and
resource limits. Candidate and live cluster activity require their documented
admission and approval. No submission, push or deployment is implied.

For a move to another Windows laptop, see the [local Git bundle and Chroma checkpoint guide](docs/LAPTOP-HANDOFF.md).
