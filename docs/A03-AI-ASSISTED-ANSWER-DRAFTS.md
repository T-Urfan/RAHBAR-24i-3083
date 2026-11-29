# RAHBAR human completion package — AI-assisted answer drafts

These are plain-language drafts based on the project sources and saved runs. Use them
to check your understanding and prepare your own submission. The questions here are
AI-authored. The review notes are AI suggestions. No human authorship, review,
identity, contribution or approval is recorded by this file. Return your actual
decisions in the [human completion package](../HUMAN-COMPLETION-PACKAGE.md).

## 1. Eight example questions and answers

These examples correspond to H1–H8. They use the Batch A policies. Each source is page 1.

| ID | Example question | Draft answer | Source |
|---|---|---|---|
| H1 | I borrow an equipment kit on a school day. How long can I keep it, and where do its cables go when I return it? | You can keep the kit for five business days. Bring every cable and adapter back to the equipment desk. | [Equipment Lending](../eval/a03-data/batch-a/equipment.md) |
| H2 | Can I book the media studio for a three-hour session, and can a production coordinator request another slot to rehearse? | A single booking is limited to two hours. A production coordinator may request a separate rehearsal slot. The policy describes a request, so it gives no assurance that the slot will be granted. | [Studio Booking](../eval/a03-data/batch-a/studio.md) |
| H3 | What should I send in for the bursary, where should I send it, and when is the application due? | Send your course registration summary to the scholarship office. The application deadline is March 12. | [Bursary Applications](../eval/a03-data/batch-a/bursary.md) |
| H4 | I’m volunteering at the garden. When and where should I show up for orientation, and what should I bring? | Orientation is on Saturday beside the greenhouse. Bring sturdy footwear. The policy gives the day but leaves the start time unspecified. | [Campus Garden](../eval/a03-data/batch-a/garden.md) |
| H5 | I need to print a colour handout. Can I use the campus kiosk, and how many sheets does the weekly credit cover? | The kiosk handles monochrome jobs only. The credit covers twenty sheets per student each week. | [Print Credit](../eval/a03-data/batch-a/printing.md) |
| H6 | What should I record before using the bike shelter, and when may staff remove an abandoned bike? | Register your bike’s frame serial number before using the shelter. Staff may remove cycles considered abandoned after fourteen days. | [Bicycle Parking](../eval/a03-data/batch-a/parking.md) |
| H7 | Can I keep working in the night lab until 9:30 PM if a tutor stays with me? | No. Access ends at 9 PM. A lab tutor must stay in the room while students work, and the closing time still applies. | [Night Laboratory](../eval/a03-data/batch-a/lab.md) |
| H8 | How long can I borrow a course reserve book, and where should I drop it off? | You have three hours. Return the book to the course desk on the ground floor. | [Library Course Reserves](../eval/a03-data/batch-a/library.md) |

## 2. Suggested reviews for the eight synthetic golden questions

| Golden ID | Plain-language answer | Suggested review note |
|---|---|---|
| a3-transit | The evening shuttle leaves from Gate C near the south car park. | **Accept.** The Evening Shuttle policy names the gate and its location. |
| a3-fieldwork | A supervisor signs the fieldwork risk form. | **Accept.** The coordinator keeps a copy, and the supervisor signs the form. |
| a3-practice | The room reservation is released once you’re ten minutes late. | **Accept.** Use the policy’s release point. Avoid describing exactly ten minutes as a guaranteed grace period. |
| a3-poster | The displays come down on Friday at the student union. | **Accept for Batch A.** The policy names Friday. Exclude the item from Batch B because the poster policy was withdrawn. |
| a3-hard-1 | The policy covers twenty sheets per student each week. It does not explain how double-sided jobs are counted. | **Revise.** Ask “What is the weekly print-credit limit per student?” This keeps the verified limit without assuming a duplex rule. |
| a3-hard-2 | Staff may remove abandoned bicycles after fourteen days. Being away that long does not by itself establish that a bicycle is abandoned. | **Revise.** Ask “After how long may staff remove a bike that has been classified as abandoned?” |
| a3-hard-3 | If the question refers to the evening shuttle, catch it at Gate C near the south car park. | **Revise.** Name the evening shuttle in the question. A driver checking IDs is too vague on its own. |
| a3-uncovered-1 | The Batch A policies don’t explain how to apply for a diplomatic passport. | **Accept as an abstention case.** The [Batch A manifest](../eval/a03-data/batch-a.json) covers campus policies and contains no passport policy. |

## 3. Suggested faithfulness notes for the eight real baseline answers

The answer column quotes the saved Batch A responses. These notes are an AI
reading of the cited evidence. Keep the evaluator’s human fields blank until a
human checks the actual retrieved context and records their own decision.

| Golden ID | Saved answer | Suggested assessment and rationale |
|---|---|---|
| a3-equipment | five business days | **Supported.** The cited Equipment Lending passage states exactly that loan period. |
| a3-studio | two hours | **Supported.** The cited Studio Booking policy caps a single reservation at two hours. |
| a3-bursary | March 12 | **Supported.** The Bursary Applications passage identifies March 12 as the last day to apply. |
| a3-garden | Saturday | **Supported.** The Campus Garden passage places orientation on Saturday. |
| a3-printing | twenty | **Grounded number, ambiguous unit.** The citation says twenty sheets per student per week. The question asks about pages, and the model gives only a number. I would flag the answer for review rather than treat it as a clear statement of the policy. A clearer answer is “twenty sheets per student per week.” |
| a3-parking | 14 days | **Incomplete on its own.** The citation permits removal after fourteen days for abandoned cycles. The answer leaves out that condition. A clearer answer is “Staff may remove abandoned bikes after fourteen days.” |
| a3-lab | 9 PM | **Supported.** The cited Night Laboratory passage states that access ends at 9 PM. |
| a3-library | three hours | **Supported.** The cited Library Course Reserves passage gives a three-hour loan. |

See the [baseline answer worksheet](A03-ANSWER-REVIEW.md) for trace IDs and source excerpts.

## 4. Post-Batch-B and confirmation items

- **Future faithfulness rows F1–F8.** There are no completed post-Batch-B generation
  results to assess. Keep these rows blank. For a later equipment answer, use the
  [Batch B equipment policy](../eval/a03-data/batch-b/equipment.md), which changes
  the loan from five to seven business days.
- **G1–G2 and G4.** Enter the actual names, roll numbers, demo participants and
  contributions. The known instructor approval covers the secondary account. Both
  accounts belong to one person. A separate group exception needs its own confirmation.
- **G3.** Suggested factual disclosure: “I used Codex to help with implementation, tests,
  documentation and draft evaluation notes. The reports identify the results measured in
  local runs and the checks still pending.” Add only what you personally changed or
  verified.
- **G5–G7.** Use genuine PR, CI/CD, image and submission links when they exist.
  Any extension, access confirmation or permission for a retry, cluster or remote action
  must come from the authorized person.
- **G8.** The fresh A02 full-corpus answer review remains pending. Record the actual
  question IDs, answers and citations after that run. Personal engineering notes
  should describe your own experience.
