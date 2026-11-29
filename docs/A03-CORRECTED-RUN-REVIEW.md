# A03 corrected-set answer review worksheet

These are **new** real-model answers. The earlier Taha Urfan review applies to an older baseline only. The four templates began as AI-assisted draft decisions based on the saved answer and exact prompt context for each trace. Taha confirmed reviewing all 32 on 29 November 2026. The evaluator validated each set against its own saved report, and both corrected-set release gates passed.

## How Taha can complete this review

1. Open each of the four `docs/human-input/a03-corrected-rerun-*-template.json` files. Each file contains eight saved answers from one run.
2. For each row, open its `trace_file`, find the exact `trace_id`, and read the context in `prompt_attempts[0].messages[-1].content`. Compare the saved answer and citation with that context and the cited policy. The same answer text in another run still needs its own context check.
3. Check each draft `faithful` decision and `rationale` against the trace. Correct any mistake. Only after personally reviewing a row, set `reviewer` to `Taha Urfan`, `review_date` to the actual review date, `review_provenance` to `human`, and `human_confirmed` to `true`. Keep the answer hash, citations and trace ID unchanged.
4. Save all four files and tell Codex to validate them and rerun the release gate. Taha is the sole student reviewer; no second student's review is claimed.

Using two GitHub accounts does not establish a two-person group. If the handout requires a pair, confirm any solo-submission exception with the instructor separately.

| Run | ID | Question | Saved answer | Citation | Trace ID | Decision and reason |
|---|---|---|---|---|---|---|
| baseline-1 | `a3-equipment` | How long may a student borrow an equipment kit? | seven business days | equipment.md p.1 | `a43c0aa549d44507a685e0620c4c5a0b` | ____ |
| baseline-1 | `a3-studio` | How long can students reserve the media studio? | two hours | studio.md p.1 | `e38843786bcd4cbfa005e6dc2ddad0f5` | ____ |
| baseline-1 | `a3-bursary` | What is the deadline for the bursary application? | March 12 | bursary.md p.1 | `e05830040fb74380b016a1692d9ef6a0` | ____ |
| baseline-1 | `a3-garden` | Which day is campus garden orientation? | Saturday | garden.md p.1 | `f8693e4a119d4f34816524d70ddafc29` | ____ |
| baseline-1 | `a3-printing` | How many pages of print credit are granted each week? | twenty | printing.md p.1 | `f7f6fc2ad2b84bc8b5beb9fe8c4610f1` | ____ |
| baseline-1 | `a3-parking` | How long can a bicycle remain in the parking shelter before removal? | 14 days | parking.md p.1 | `e176dd81d8a24d94b7aca927726a8b13` | ____ |
| baseline-1 | `a3-lab` | When does access to the night laboratory end? | 9 PM | lab.md p.1 | `bb52a1b37d3144f795e2856796ac530a` | ____ |
| baseline-1 | `a3-library` | What is the loan duration for library course reserves? | three hours | library.md p.1 | `40b49a51d03b44b5b389c60bba6c781b` | ____ |
| baseline-2 | `a3-equipment` | How long may a student borrow an equipment kit? | seven business days | equipment.md p.1 | `b6fc6c5e6da1457a89f57e3a2357df21` | ____ |
| baseline-2 | `a3-studio` | How long can students reserve the media studio? | two hours | studio.md p.1 | `9e0a78365acd49428ccf6322ae27f084` | ____ |
| baseline-2 | `a3-bursary` | What is the deadline for the bursary application? | March 12 | bursary.md p.1 | `307eeca63d8a48a7bcab865e93c7c9a4` | ____ |
| baseline-2 | `a3-garden` | Which day is campus garden orientation? | Saturday | garden.md p.1 | `28fdba02b5754ebe8d96ceeda6f3433a` | ____ |
| baseline-2 | `a3-printing` | How many pages of print credit are granted each week? | twenty | printing.md p.1 | `92c86d2d36c941cca7ba8ba69988aa6d` | ____ |
| baseline-2 | `a3-parking` | How long can a bicycle remain in the parking shelter before removal? | 14 days | parking.md p.1 | `d0022a1b0e27476e98b12fc9764b545e` | ____ |
| baseline-2 | `a3-lab` | When does access to the night laboratory end? | 9 PM | lab.md p.1 | `dbd47fb14fad41d2ad42d4b045971b07` | ____ |
| baseline-2 | `a3-library` | What is the loan duration for library course reserves? | three hours | library.md p.1 | `68f53ac9137244629ed6eae7576e56df` | ____ |
| candidate-1 | `a3-equipment` | How long may a student borrow an equipment kit? | seven business days | equipment.md p.1 | `9cae0b1fbecc48fe8ba808b41591c719` | ____ |
| candidate-1 | `a3-studio` | How long can students reserve the media studio? | two hours | studio.md p.1 | `177e55db8f424d4b90ec690883f8fa6a` | ____ |
| candidate-1 | `a3-bursary` | What is the deadline for the bursary application? | March 12 | bursary.md p.1 | `f28f89be7b5d4a4aa8cc2db6588f85a6` | ____ |
| candidate-1 | `a3-garden` | Which day is campus garden orientation? | Saturday | garden.md p.1 | `335eee7e83114a0cada34250759bf8e3` | ____ |
| candidate-1 | `a3-printing` | How many pages of print credit are granted each week? | twenty | printing.md p.1 | `8f960af69cf843be9cbb24f0d0a05cdf` | ____ |
| candidate-1 | `a3-parking` | How long can a bicycle remain in the parking shelter before removal? | 14 days | parking.md p.1 | `be883c89eb514cd9b40159c01a289a50` | ____ |
| candidate-1 | `a3-lab` | When does access to the night laboratory end? | 9 PM | lab.md p.1 | `b9966655d30a4c50bb8109c9f8208f97` | ____ |
| candidate-1 | `a3-library` | What is the loan duration for library course reserves? | three hours | library.md p.1 | `36b3cd8f85cb4d969fef1ee920a87a51` | ____ |
| candidate-2 | `a3-equipment` | How long may a student borrow an equipment kit? | seven business days | equipment.md p.1 | `1957bb8e52b74a2db10030f1967eece2` | ____ |
| candidate-2 | `a3-studio` | How long can students reserve the media studio? | two hours | studio.md p.1 | `1c48f1abc5e44102bcd44cb020cc8085` | ____ |
| candidate-2 | `a3-bursary` | What is the deadline for the bursary application? | March 12 | bursary.md p.1 | `ba81a88f1aa2458fb236397a6928cf34` | ____ |
| candidate-2 | `a3-garden` | Which day is campus garden orientation? | Saturday | garden.md p.1 | `2c6321bbf2404c578eab03f56f28304b` | ____ |
| candidate-2 | `a3-printing` | How many pages of print credit are granted each week? | twenty | printing.md p.1 | `544567466da14d958890d4be5b9ea1e6` | ____ |
| candidate-2 | `a3-parking` | How long can a bicycle remain in the parking shelter before removal? | 14 days | parking.md p.1 | `5fa40181e683458880e359d99588c3ff` | ____ |
| candidate-2 | `a3-lab` | When does access to the night laboratory end? | 9 PM | lab.md p.1 | `ff002fe0383f42c8bf5e950a7f555fd6` | ____ |
| candidate-2 | `a3-library` | What is the loan duration for library course reserves? | three hours | library.md p.1 | `593d08aad4314b088a687b1759f599c0` | ____ |

For each row, use its `trace_id` to inspect the exact retrieved context in the listed trace file in the JSON template. Enter a boolean `faithful`, the actual `reviewer`, a short source-based `rationale`, and the `review_date`. Keep the answer hash and citations unchanged. The release gate needs valid labels for each baseline and candidate repeat.
