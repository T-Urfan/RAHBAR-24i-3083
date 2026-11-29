# Human completion package

**Status — pending genuine human input.** All blank fields are intentional. Paths are
relative to the repository root. Keep existing reports, results, traces and datasets in place.

## Return instructions

Fill a copy at `docs/human-input/HUMAN-COMPLETION-RETURN.md` or reply in one
chat message using the section and row IDs. Acceptable formats are UTF-8 Markdown
or TSV for written questions and review decisions, and a labeled photo or scan
for handwritten questions. For a scan, include the writer, expected answer and
source reference for every question. Faithfulness labels can also use the JSON
array described below. Use new filenames and keep separate files for separate
measured reports. Return the sections that can be completed now. Leave future
run labels blank until their reports exist. Do not send credentials.

## 1. Eight original questions — A03 Part B1

A group member writes the question in their own words and supplies its expected
answer and supporting passage. All suggested references are page 1 of the indexed
Batch A Markdown sources. Name the actual writer for each row. If using another
source, specify its filename, version or date, and page. Keep AI-authored drafts
separate.

| ID | Source policy and page | Actual writer | Original question | Expected answer | Supporting passage |
|---|---|---|---|---|---|
| H1 | [Equipment Lending, p. 1](eval/a03-data/batch-a/equipment.md) | ____ | ____ | ____ | ____ |
| H2 | [Studio Booking, p. 1](eval/a03-data/batch-a/studio.md) | ____ | ____ | ____ | ____ |
| H3 | [Bursary Applications, p. 1](eval/a03-data/batch-a/bursary.md) | ____ | ____ | ____ | ____ |
| H4 | [Campus Garden, p. 1](eval/a03-data/batch-a/garden.md) | ____ | ____ | ____ | ____ |
| H5 | [Print Credit, p. 1](eval/a03-data/batch-a/printing.md) | ____ | ____ | ____ | ____ |
| H6 | [Bicycle Parking, p. 1](eval/a03-data/batch-a/parking.md) | ____ | ____ | ____ | ____ |
| H7 | [Night Laboratory, p. 1](eval/a03-data/batch-a/lab.md) | ____ | ____ | ____ | ____ |
| H8 | [Library Course Reserves, p. 1](eval/a03-data/batch-a/library.md) | ____ | ____ | ____ | ____ |

Writer confirmation and date ____  
TSV columns — `id, writer, question, expected_answer, source, page, supporting_passage`.

The integration target is `eval/golden.jsonl`. Validated human entries
get `author_type: human`, the actual `author`, and a
`relevant` document/page record. Revalidate the Batch B question set
separately for changed and withdrawn policies. Adding human questions changes the
dataset hash. Preserve the original baselines and use a comparable dataset for
final qualification. The existing synthetic drafts D1–D8 remain outside the
golden set.

## 2. Review eight existing synthetic questions — A03 Part B1

Read the policy, check the wording and expected answer, and enter **Accept** or
**Revise** with a source-based note. If revising, supply the corrected wording,
expected answer or source. For the unanswerable item, verify against the whole
Batch A corpus. The poster entry is part of Batch A only. The Batch B policy
withdrawal does not invalidate its Batch A label.

Reviewer **Taha Urfan**  Date **2026-11-28**

| Golden ID | Question | Expected answer or behavior | Source | Decision | Reason or correction |
|---|---|---|---|---|---|
| a3-transit | Where does the evening shuttle depart? | Gate C, near the south car park | [Evening Shuttle, page 1](eval/a03-data/batch-a/transit.md) | Accept | The transit policy confirms that the evening shuttle is located at Gate C near the south car park. |
| a3-fieldwork | Who signs the fieldwork risk form? | A supervisor | [Fieldwork Safety, page 1](eval/a03-data/batch-a/fieldwork.md) | Accept | The fieldwork policy explicitly requires a supervisor to sign the risk form. |
| a3-practice | How late can someone arrive for a music practice reservation? | The reservation is released after ten minutes of lateness | [Music Practice Rooms, page 1](eval/a03-data/batch-a/practice.md) | Accept | The practice policy confirms that reservations are released after ten minutes of lateness. |
| a3-poster | When are poster displays taken down? | Friday | [Poster Display, page 1](eval/a03-data/batch-a/poster.md) | Accept | The poster policy specifies Friday. Accept for Batch A only. |
| a3-hard-1 | What weekly sheet limit is stated, and does the policy explain how double-sided printing counts? | Twenty sheets; the double-sided counting rule is unspecified. | [Print Credit, page 1](eval/a03-data/batch-a/printing.md) | Revise | The policy specifies twenty sheets per week but does not explain how double-sided printing is counted. |
| a3-hard-2 | After how long may staff remove an abandoned bicycle? | After fourteen days. | [Bicycle Parking, page 1](eval/a03-data/batch-a/parking.md) | Revise | The policy concerns abandoned bicycles, not every bicycle left for fourteen days. |
| a3-hard-3 | The driver asks for identification. Which place do I go to catch that ride? | Evening shuttle from Gate C. Check whether the clue identifies the subject clearly enough. | [Evening Shuttle, page 1](eval/a03-data/batch-a/transit.md) | Accept | The transit policy associates the driver's ID check with the evening shuttle from Gate C. |
| a3-uncovered-1 | How do I apply for a diplomatic passport? | Abstain. There is no supporting source label. | [Batch A manifest](eval/a03-data/batch-a.json) | Accept | The Batch A corpus does not contain a diplomatic passport application procedure, so abstention is appropriate. |

TSV columns — `id, decision, review_note, correction, reviewer, date`.
Genuinely reviewed records retain `author_type: synthetic` and get
`reviewed_by` and `review_note` after receiving the decisions.
The six extra Part E labels in `eval/a03-data/golden-updated.jsonl`
are synthetic. The optional D1–D8 draft reviews in
[the earlier worksheet](docs/A03-GOLDEN-REVIEW.md) are separate.

## 3. Review eight existing model answers — A03 Parts B and C

These are actual Batch A baseline responses. Their answer hashes and citations
match between the two saved repeats. The human reviewer must inspect the exact
retrieved context for each report being labeled and give a Supported or
Unsupported decision and a short rationale. Useful context and trace IDs are in
[the existing answer worksheet](docs/A03-ANSWER-REVIEW.md).

Reviewer **Taha Urfan**  Date **2026-11-28**

| Golden ID | Recorded answer | Cited policy | Trace ID | Decision | Rationale |
|---|---|---|---|---|---|
| a3-equipment | five business days | [equipment.md p. 1](eval/a03-data/batch-a/equipment.md) | 2032a4f94f0545a8869c2bbddd75d8b0 | ____ | ____ |
| a3-studio | two hours | [studio.md p. 1](eval/a03-data/batch-a/studio.md) | 8f993ed3d2c94d329d70c1be965db7d2 | ____ | ____ |
| a3-bursary | March 12 | [bursary.md p. 1](eval/a03-data/batch-a/bursary.md) | 8f7d4070cae74bb5a8cd4c108849c07c | ____ | ____ |
| a3-garden | Saturday | [garden.md p. 1](eval/a03-data/batch-a/garden.md) | 860db5a1e4f44615a26a3f83e352272a | ____ | ____ |
| a3-printing | twenty | [printing.md p. 1](eval/a03-data/batch-a/printing.md) | b775999298ae40948895644eadf1df26 | ____ | ____ |
| a3-parking | 14 days | [parking.md p. 1](eval/a03-data/batch-a/parking.md) | 3615bc4f49644b52a48a07174eaa6917 | ____ | ____ |
| a3-lab | 9 PM | [lab.md p. 1](eval/a03-data/batch-a/lab.md) | 03de9b6902de41209c064c1236bea7d5 | ____ | ____ |
| a3-library | three hours | [library.md p. 1](eval/a03-data/batch-a/library.md) | bbb7518f4b7d4fe3ba25d19682ac8b3b | ____ | ____ |

The raw reports are
`eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-1.json` and
`eval/results/a03-ollama-isolated/evaluation-dual/k5-repeat-2.json`.
The trace directory is `traces/a03-ollama-isolated-dual/`. Use the
[saved blank template](eval/results/a03-ollama-isolated/baseline-k5-repeat1-human-labels-template.json)
or generate one per report. Suggested return filenames are
`docs/human-input/a03-baseline-k5-repeat-1-labels.json` and
`docs/human-input/a03-baseline-k5-repeat-2-labels.json`.

## 4. Post-Batch-B faithfulness worksheet — A03 Parts B, D and E3

**Blocked pending actual generation.** Use
`eval/a03-data/batch-b-questions.jsonl` for the version-aware evaluation.
The [verified runbook](docs/A03-VERIFICATION.md#post-batch-b-generation-admission)
documents the guarded evaluation. Its future raw report paths are
`eval/results/a03-batch-b-{timestamp}/evaluation/k5-repeat-1.json`
and `k5-repeat-2.json` in the same directory, with traces under
`traces/a03-batch-b-{timestamp}/`. Replace placeholders with actual
artifact names after generation. Candidate labels are separate and wait for a full
candidate run. Batch A decisions do not transfer to Batch B or the candidate.

1. Record the report, repeat, seed, models and pinned collection. Generate a fresh
   label template from that report.
2. Select at least eight distinct answered-from-context clean cases per report.
   Include hard and version-sensitive cases when available. Record abstentions
   separately. If fewer than eight eligible answers exist, faithfulness stays pending.
3. Read the answer and exact retrieved context in the trace. Check material claims,
   citations, pages and policy versions. Mark **Supported** only when the retrieved
   context supports every material claim. Mark **Unsupported** for a material
   mismatch or missing support. Cite the passage in your rationale. Send ambiguous
   cases for human adjudication before submitting a final decision.
4. Return the completed rows and preserve the raw report and traces. This workflow
   uses human review directly. A03 requires reporting judge agreement with at least
   eight human labels if an LLM judge is used.

Raw report path ____  
Trace directory ____  
Repeat, seed, model and pinned collection ____  
Reviewer **Taha Urfan**  Date **2026-11-28**

| Row | Golden ID and trace ID | Exact answer | Citations and supporting passage with version | Supported or Unsupported | Human rationale |
|---|---|---|---|---|---|
| F1 | ____ | ____ | ____ | ____ | ____ |
| F2 | ____ | ____ | ____ | ____ | ____ |
| F3 | ____ | ____ | ____ | ____ | ____ |
| F4 | ____ | ____ | ____ | ____ | ____ |
| F5 | ____ | ____ | ____ | ____ | ____ |
| F6 | ____ | ____ | ____ | ____ | ____ |
| F7 | ____ | ____ | ____ | ____ | ____ |
| F8 | ____ | ____ | ____ | ____ | ____ |

For Markdown or TSV, identify the exact report and include the golden and trace
IDs. For JSON, copy the generated array to a new file, for example
`docs/human-input/a03-batch-b-{timestamp}-k5-repeat-1-labels.json`.
Keep `id`, `answer_sha256`, and `citations`
exactly as generated. Set `faithful` to the JSON boolean
`true` for Supported or `false` for Unsupported. Enter a
nonempty `reviewer` and `rationale`. Omit unreviewed rows
from the completed array and keep the original blank template separately.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
# Set the paths and trace ID to actual values. Use fresh output filenames.
& $py -m eval.a03 review --report $rawReport --output $newBlankTemplate
& $py -m eval.a03 trace $traceDirectory --id $traceId
# Run only after receiving genuine decisions.
& $py -m eval.a03 review --report $rawReport --labels $completedLabels --output $newReviewedReport
```

Keep the reviewed output separate from the raw file. Label validation is one part
of evidence collection. Full qualification and live acceptance remain separate.

## 5. Contribution, authorship and approval confirmations

| ID | Item for the user, group member or instructor | Confirmation or evidence link |
|---|---|---|
| G1 | A03 identity and demo attendance. Taha Urfan (24I-3083) reports working solo; confirm whether the instructor has accepted a solo submission where the handout calls for a pair. | Solo identity supplied; instructor exception not documented. |
| G2 | Record Taha's actual contributions with verified files or commit/PR links. Do not invent a second student's contribution because two GitHub accounts were used. | Contribution details need Taha's confirmation. |
| G3 | Confirm AI use. Identify the tools, work they shaped, what the students changed or verified and why. Integrate the confirmed A02 disclosure into `docs/AI-USAGE.md`. A03 calls for a two- to three-line report statement. | ____ |
| G4 | The recorded second-account arrangement uses two accounts belonging to Taha. This does not satisfy a two-person contribution requirement; supply the instructor's decision on any solo exception. | Instructor decision not documented. |
| G5 | Confirm A02 protected-main PR review by an actual authorized reviewer and successful CI requirements. Confirm the corpus nomination PR if recorded. Supply genuine red-to-green PR evidence, the successful CD run and SHA-tagged Docker Hub links once available. Confirm instructor access if the repository is private. | ____ |
| G6 | Confirm any needed instructor-approved extension or accepted submission availability, given the A02 handout's published deadline. Confirm the actual team submission owner and repository/CI/image links when ready. | ____ |
| G7 | When prerequisites exist, give separate explicit permission for the top-k 6 retry, any live disposable cluster mutation, and any external GitHub, registry or submission action. Name the operation and target context/account. The candidate also requires sustained 4.5 GiB admission. | ____ |
| G8 | After the A02 full-corpus run, check generated answers for correctness, grounding and unsupported claims in the actual results. Record exceptions with the golden question ID, citation, expected policy and the real result path. Confirm any first-person engineering experience described in the submission. | ____ |

The actual A03 demo, its screenshots and live evidence have infrastructure
prerequisites. Group confirmations do not establish those outcomes or confer
authorization to publish.

## Requirement checklist

| Pending action | Requirement it satisfies |
|---|---|
| Eight original questions, writer and source/page reference | A03 B1 authorship, provenance and ground truth |
| Eight actual synthetic-question decisions | A03 B1 manual review |
| Review the saved baseline answers | A03 Part B faithfulness and Part C comparison |
| Review real post-Batch-B answers after generation | A03 Part B and E3, with trace evidence for D and the report |
| Review real candidate answers after a complete candidate run | A03 Parts C and F evaluation evidence |
| Confirm identities, contributions, demo attendance and AI use | A03 submission and Part G, A02 §8 AI disclosure |
| Confirm real PR approval, workflow evidence and instructor access | A02 §§6 and 8 |
| Confirm accepted submission conditions and owner | A02 §8 and A03 team submission/demo requirements |
| Authorize named retry, cluster or publication action when ready | Master plan approval boundaries |

All human decisions in this package remain pending.

[Separate AI-assisted answer drafts](docs/A03-AI-ASSISTED-ANSWER-DRAFTS.md) are available as study notes. Return human decisions in the blanks above.
