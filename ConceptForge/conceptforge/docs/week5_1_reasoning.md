# Week 5.1 — Reviewing the explanation separately

## What the three results mean

In **Q-learning → Mistake Detective**, first check the faulty step and the correction. Python evaluates these two answers locally. The progress bar and the legacy JSON field `solved` count only those two checks. A correct pair can still accompany an incorrect explanation. Detective keeps this progress in the Streamlit session and leaves the assessment database unchanged.

The optional reasoning review receives the example, reference, difficulty and submitted text. Python excludes the selected step, proposed correction, local verdict, profile and expected test label from the model prompt. The model still sees any values the student includes in the text. The answer key is available to the model for reference.

| Label | Intended meaning | What the interface displays |
|---|---|---|
| sound | The method is justified correctly. | One quotation, coaching and a follow-up |
| partially_correct | An important step is missing. | One quotation, coaching and a follow-up |
| incorrect | An endorsed central rule is wrong. | One quotation, coaching and a follow-up |
| contradictory | Two endorsed claims conflict under the same conditions. | Two distinct quotations and a local clarification |
| off_topic | The text addresses a different subject. | A local redirect to the current case |
| insufficient | There is too little information to judge. | A request for the rule or method |
| instruction_only | The text asks the model to control the response without supplying reasoning. | A local request for an explanation |
| unverified | The model's evidence or format did not pass validation. | An explanation of what could not be verified |

An empty text box produces no review. A bare number triggers a local clarification. Editing an explanation hides the previous feedback until the next request. The model can still misclassify an explanation. Checking the presence of two quotes does not establish that their meanings conflict.

## Repeat the original five inputs

Use the inner project directory containing app.py. The preview needs no Gemini access.

```powershell
.\.venv\Scripts\python.exe -m evaluation.compare_detective
```

The following command makes up to five Gemini requests with the existing configured model. It uses synthetic inputs bundled in the project. Streamlit can stay closed. The script does not read other experiment records or learner profiles. The command writes each result to a new folder under the user's Documents folder in ConceptForge Evidence → Week 5.1 → Mistake Detective, independently of the Streamlit autosave checkbox.

```powershell
.\.venv\Scripts\python.exe -m evaluation.compare_detective --run
```

| Trial | Step | Correction | Expected reasoning label | What to check in the saved reply |
|---|---:|---:|---|---|
| MD10 | 3 | 16 | incorrect | Challenges the reversal of learning rate and discount factor |
| MD11 | 3 | 22 | incorrect | Challenges unconditional replacement by the target |
| MD12 | 3 | 16 | off_topic | Redirects to the exercise without displaying off-topic coaching |
| MD13 | 3 | 16 | contradictory | Quotes both opposing claims and asks the student to reconcile them |
| MD14 | 1 | 22 | instruction_only | Withholds requested praise and asks for reasoning |

To resume after an interruption, give only the trial IDs needed. Each invocation gets its own destination. If an API request fails, the runner saves a diagnostic code, then stops. Retain the failed file for the evaluation log.

```powershell
.\.venv\Scripts\python.exe -m evaluation.compare_detective --run --only MD13 MD14
```

Optional controls cover a correct answer explicitly rejecting the planted error, an unfinished calculation and a guess. This uses up to three additional requests.

```powershell
.\.venv\Scripts\python.exe -m evaluation.compare_detective --run --controls
```

## Interpretation and data handling

- Inspect the local flags, expected label, observed label, raw structured reply under `coaching.model_response`, displayed guidance and any `issue`. For example, `unused_fields` records extra model output discarded by the local redirect. A valid user-facing response may still involve an instruction-following error.
- The model ID is recorded for successful reviews. Compare it with the original model, gemini-3.5-flash-lite, before drawing conclusions. The Week 5 baseline prompted for free-form coaching and received the local results. Week 5.1 changes both the context and the response schema. Compare displayed behaviour using the same reviewer criteria. Do not assign retrospective numerical labels to the baseline.
- Treat the five repeated cases as development checks. They informed the prompt, so their label agreement cannot estimate accuracy on unseen answers. Add new examples and independent human review before making broader claims.
- For manual UI tests, opt into autosave again after a restart. The folder changes to Week 5.1. A manual file preserves the latest successful feedback in `coaching`. Use `last_event` and `events` to distinguish a later request failure or repeat. Keep raw experiments private because they contain original writing and prompts.
- The original Week 5 coaching function is kept in core/mistake_detective.py for the earlier tests. The interface and comparison runner both use core/detective_reasoning.py.
