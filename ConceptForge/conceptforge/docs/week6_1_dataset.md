# Week 6.1 — Reviewing Q-learning explanations

## Purpose

This is a fixed set of 50 fictional student responses to the ten questions in **Assessment**. It supports a later comparison of prompting strategies. Week 5.1's Mistake Detective cases remain separate. This stage uses no model requests, API credentials or learner profiles.

The responses, draft labels and rationales were generated with ChatGPT assistance. They are provisional. A reviewer supplies an independent first judgement before seeing the draft, then records how each disagreement was settled. Describe these as synthetic, human-reviewed examples only after doing that work. The draft and the reviewed labels are not two independent human annotations.

| Concept | Questions | Pilot | Held-out test |
|---|---|---:|---:|
| M01 Learning rate | A and B | 2 | 8 |
| M02 TD target and Q-value update | A and B | 2 | 8 |
| M03 Discount factor | A and B | 2 | 8 |
| M04 Estimates and optimality | A and B | 2 | 8 |
| M05 Model-free learning | A and B | 2 | 8 |
| **Total** | **10** | **10** | **40** |

Each question has one pilot response and four test responses. The split holds out new wording of answers to familiar questions. It cannot establish performance on unseen questions, other subjects or real learners. Avoid tuning prompts on the held-out answers. The test set contains few examples per concept, so report counts with percentages.

## Run locally

Open PowerShell in the folder containing app.py. From there run the following commands.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m evaluation.assessment_dataset
.\.venv\Scripts\python.exe -m streamlit run evaluation/review_assessment.py --server.address localhost --server.port 8502
```

Open http://localhost:8502 if the browser does not open automatically. Use one review window. The existing learning application can stay open on its usual port. The command-line check reads the dataset and reports its fingerprint and review status. It never writes experiment records.

## First pass

1. Start with **Pilot · 10**. Leave the held-out set until the prompting strategies and scoring rules have been agreed. Keep the draft key file closed.
2. Read the question and response. Use the reference and marking criteria if helpful. Select a reasoning judgement and a misconception label independently.
3. Choose **Save and continue** before leaving the screen. Each save is written immediately. Reopening the tool selects the first unanswered case. You may revisit a saved judgement using the case selector before completing the first pass.
4. Saving the last answer closes the first pass for that set. The tool then shows any disagreements with the draft. Re-read the evidence, select your final judgement and label, and briefly explain the decision. Either interpretation can be revised. Document any persistently ambiguous examples in your methodology.
5. Check the summary and select **Finalise pilot labels** once satisfied. The tool refuses to overwrite a finalised set. Run the command-line check again to confirm the status. Keep the files for the comparison.
6. Apply the same process to **Held-out test · 40** before inspecting any model predictions for that set.

### How to mark a response

| Reasoning judgement | Decision rule |
|---|---|
| Correct | The answer addresses the required parts accurately. Equivalent language or calculations count. |
| Partially correct | At least one meaningful step is correct but the explanation is incomplete. |
| Incorrect | The response endorses a demonstrably incorrect rule or makes a clear calculation error. |
| Uncertain | A guess, contradictory claims, an unrelated answer or insufficient evidence prevents a confident judgement. |

Use the question's misconception code only if the answer explicitly endorses that misconception. Select NONE for a different error, an omission, or a claim that the writer explicitly rejects. Correct and uncertain answers always receive NONE. The question code specifies the only eligible misconception. This task measures detection of that particular error within a known question, rather than unrestricted classification among five possible misconceptions.

For example, consider an unrelated practice calculation with old Q = 8, target = 14 and learning rate = 0.5. A student who stores the change of 3 has made a clear error but has not stored the target. A student who stores 14 because they always overwrite Q with the target explicitly endorses M02. The correct stored value is 11.

## Records and reproducibility

The review folder is under the home directory in Documents / ConceptForge Evidence / Week 6.1 / Assessment. It is separate from the repository. Notes are saved locally as plain text. Keep them free of personal details.

- The two review files, pilot_review.json and test_review.json, retain first-pass judgements and resolutions.
- The two final files, pilot_final.json and test_final.json, contain the reviewed labels, UTC time and fingerprints. Re-running the checker verifies consistency with the local review and dataset. The fingerprints help detect accidental changes.
- The dataset fingerprint includes the responses, splits, draft key, questions, reference answers and marking criteria. Keep a copy of the exact source version used. If a mismatch appears, preserve the original files and check which version was used before resuming.
- The first-pass agreement figure compares a reviewer with an AI draft. It is **not a Gemini performance result**.

## Protocol for the next stage

Use only the pilot to debug prompts. Fix the model, settings, question text, task, output format, language level and feedback style across conditions. Vary only the intended prompt content. Keep labels, reviewer notes, rationales and case identifiers out of the model input. The inputs helper returns only the routing ID, question ID and answer. Resolve question text locally and send only the intended question context and response.

Agree on scoring before looking at test results. Store raw model decisions separately from the application's validated decisions. Report request errors, retries and validation failures separately. Distinguish an intended uncertain prediction from a local fallback. Evaluate both correctness and the presence of the specific misconception. Report false positives on wrong answers that lack evidence for the named misconception. Review educational feedback separately. One complete pass of three strategies over 40 held-out responses would involve 120 requests before retries. This package makes none.
