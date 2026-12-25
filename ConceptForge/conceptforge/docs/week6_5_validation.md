# Week 6.5 | Assessment feedback and offline replay

This update applies to **Assessment**. The Week 6.3 experiment still uses the original ql-1.4 checks. Mistake Detective, the 125 locked ratings, the prompts and the model settings stay unchanged.

## Check the installation

Run these commands from the folder containing app.py. The replay reads the original Week 6.3 test report under Documents. It makes no Gemini calls and never opens a learner profile.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m evaluation.replay_feedback --export
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The optional export goes to `Documents/ConceptForge Evidence/Week 6.5/Assessment/replay.json`. It includes model replies and quotations. Keep it outside version control. Repeating the export accepts identical results and refuses to replace a different report. Omit `--export` to print the summary only. If needed, use `--input "path to analysis.json"` with the original held-out report.

## Try it locally

1. Select **Q-learning**, **Assessment** and **Guest**. Choose **Estimates and optimality**, question **B**.
2. Open **Show a hint**. The hint asks you to compare East and North. It makes no request and changes no profile.
3. Enter `IDK` and choose **Check my reasoning**. Expect a local clarification about the two estimates. There should be no mark or misconception.
4. Choose **TD target and Q-value update**, question **A**. Enter `16` alone. The local numerical check should recognise the number and ask for the method. These checks need no Gemini quota.

As before, submitting a written explanation normally sends it to Gemini. A learner can open the hint without submitting. Leave out personal details.

## Design

- The screen calls `core.assessment_feedback.diagnose`. This wraps one original diagnosis and applies ql-1.5 locally. Detailed attempt records retain the original model response, version and policy action.
- When the learner signals an unresolved conflict or a guess, the system asks a focused question and clears the misconception. A reported TD target without a clear indication of what should be stored triggers a request for the final update. The existing profile rule excludes these ungraded attempts.
- A withheld diagnosis stays withheld. The learner gets a separate, locally written hint based on the exercise. A few wording checks also replace potentially misleading explanations with local guidance while preserving the original validated diagnosis. In these cases a clear diagnosis can still enter the profile.
- For a blank final numerical field, a limited fallback checks an explicit percentage movement and final Q-value from the same verified quotation. The percentage, starting value, direction if given and final result must match the exercise. A clearly rejected alternative in an earlier sentence can be ignored. The original model field remains available for audit. The fallback runs only after a missing-update failure.
- These English text checks cover selected patterns. They can miss paraphrases or ask for clarification unnecessarily. A passing check cannot guarantee a factual explanation.

## Interpretation

The offline comparison pairs each saved reply with the same response processed through the new checks. A joint match requires both the reference verdict and the exact misconception code. An explicit uncertain verdict can match an uncertain reference. Withheld assessments earn zero joint credit. Each strategy has 40 responses. A hint beside a withheld result does not make the diagnosis available.

The earlier results informed these checks. Treat this replay as development evidence. It does not measure generalisation. The archived experiment used three assessment prompts and stored plain feedback text. The live app additionally applies its explanation styles. The replay does not test fresh model behaviour or all rendered styles.

Keep the Week 6.4 ratings attached to the text actually rated. New hints have no human scores. A future study should use fresh answers, including valid paraphrases, rejected alternatives and conflicting statements. Measure unnecessary clarifications, unsupported diagnoses, factual errors and the usefulness of next steps separately.

## Development replay results · 25 December 2026

The original 120 saved replies were processed again offline. No model resampling was involved. The first figure in each pair is ql-1.4 and the second is ql-1.5.

| Strategy | Joint matches out of 40 | Explicit uncertainty | Withheld |
|---|---:|---:|---:|
| A · Basic | 27 → 30 | 2 → 6 | 3 → 3 |
| B · Structured | 34 → 36 | 5 → 6 | 2 → 1 |
| C · Structured with reference and rubric | 37 → 38 | 4 → 5 | 0 → 0 |
| All 120 replies | 98 → 104 | 11 → 17 | 5 → 4 |

Five extra matches came from requests for clarification that agreed with an uncertain reference. These involved W6-032 A, W6-047 A/B/C and W6-048 A. The sixth came from W6-022 B, where the model left the numerical field blank but the student explicitly stated a verified final value of 36. For W6-030 A, removing an unsupported M02 diagnosis still left a discrepancy. The revised check requested clarification and the reviewed reference gave partial credit.

Of 120 replies, 94 passed through unchanged. The system issued 17 clarifications, offered four separate hints beside withheld assessments, replaced four suspect explanations and recovered one missing number. There were 99 definite judgements, of which 90 matched both reference labels. There had been 104 definite judgements with 89 matches under the original validator.

All five texts rated misleading in Week 6.4 were redirected on replay. Four were replaced by local hints, and one guess led to a clarification. These specific examples influenced the development of the rules. No accuracy or usefulness score can be assigned to their replacements without a new review. The references for the original study were human-reviewed with AI assistance.
