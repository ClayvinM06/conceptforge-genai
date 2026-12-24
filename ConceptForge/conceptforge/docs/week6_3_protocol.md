# Week 6.3 — Held-out assessment protocol

**Protocol** 6.3-test-1 · **Question** How does adding a marking procedure and then a worked reference with a rubric change agreement with reviewed Q-learning labels?

## Before recording predictions

Keep this file with the source version used for the study. Run PowerShell from the folder containing app.py. The installer adds files only. It leaves the Week 6.1 review and the pilot records intact.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m evaluation.heldout
.\.venv\Scripts\python.exe -m evaluation.heldout --pilot-report
```

The preview is read-only. The pilot report reads the original Week 6.2 pilot.json and final Week 6.1 pilot judgements, replays validation and writes charts and tables locally. It is optional and uses no Gemini requests. If the original files were moved, restore them to their original evidence folders first. Do not copy pilot labels into the test set.

1. Review the scoring rules below before opening the test cases. Keep an unmodified copy of the experiment code. For a dated record, commit this protocol before collecting predictions.
2. Launch the existing review interface.

```powershell
.\.venv\Scripts\python.exe -m streamlit run evaluation/review_assessment.py --server.address localhost --server.port 8502
```

3. Open http://localhost:8502 and select **Held-out test · 40**. Judge each response using the question, solution and criteria. Keep the draft key closed. Do not consult a model for initial decisions. Marking may be paused after any saved judgement. Save before closing the window.
4. Save both a reasoning verdict and the listed misconception or NONE. Incomplete work can deserve partial credit. Endorsing a false rule or a clear calculation error merits incorrect. A guess, contradictory answer or insufficient evidence can merit uncertain. Choose the code only when supported by the text. An omission or unrelated mistake alone does not establish a named misconception.
5. The first pass closes on the last save. Resolve differences on their merits and record the reason. Keep your original judgement if justified. Finalise the test labels only after checking the review table. The runner checks the frozen records before live use.
6. Re-run the preview. It should show 40/40 saved and finalised. No results or suggested labels appear in preview mode.

## Design

The held-out set comprises four synthetic answers to each of ten existing questions, eight answers per topic and 40 answers overall. Ten pilot examples are excluded. The same 40 cases receive all three strategies once, with the six order permutations rotated across cases. This produces 120 planned replies. The cases are paired across conditions and share questions. They are not 120 independent students.

| Arm | Prompt |
|---|---|
| A | Common basic prompt, JSON contract, question, givens and eligible misconception definition |
| B | A plus the pilot's four-step marking procedure |
| C | B plus the reference solution and question-specific criteria |

The comparison uses the Week 6.2 prompt builder and Gemini client. Only the prompt is transmitted. The learner profile, local verdict, review notes, expected labels and case ID stay out of requests. The local plan fingerprint covers the complete ordered list of prompts and routing information. It is checked without displaying the answers. The temperature is 0.2, the configured model is gemini-3.5-flash-lite, the validator is ql-1.4 and the output uses the same Diagnosis schema. The runner checks the SDK version when resuming.

## Live phase

Only --run initiates Gemini requests. These may consume quota or incur charges. Start with one batch of three after finalising. The console prints saved progress without disclosing predictions.

```powershell
.\.venv\Scripts\python.exe -m evaluation.heldout --run --limit 3
```

Use the same command for another small batch. To allow the entire remaining queue, use the following command.

```powershell
.\.venv\Scripts\python.exe -m evaluation.heldout --run --limit 120
```

The cap counts new attempts, including errors. The default is three. Each invocation pauses five seconds between requests. A service error saves a diagnostic code and pauses the batch. After service or quota recovery, reuse --run to retry the first pending prompt. Returned replies, including malformed ones, are retained and never intentionally resampled. An interruption between a remote call and saving it can leave an unrecorded attempt. Check the preview after a crash. Never delete or edit the evidence to improve results. Leave the log and prompts unchanged during collection.

## Scoring rules

The primary outcome is raw joint agreement. For each strategy count cases matching both the reviewed verdict and exact misconception label out of 40. Raw refers to the structured model output before local validation. Repeat these counts on the validated output as a secondary outcome. An unparseable response earns zero raw and validated credit. A parseable but withheld reply counts towards raw scoring and earns zero validated credit. Request failures are separate operational events. Reports require one returned reply per case and strategy.

| Quantity | Definition |
|---|---|
| Verdict and tag agreement | Exact matches on each field separately, divided by all cases |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| F1 | 2TP / (2TP + FP + FN) |
| False-positive rate | FP / (FP + TN) |
| False-negative rate | FN / (FN + TP) |
| Uncertain rate | Explicit uncertain decisions at the given stage divided by all replies |
| Validation failure rate | Withheld replies divided by returned replies |
| Request error rate | Failed requests divided by all attempts, including retries |

Binary detection treats a named misconception as positive and NONE as negative. It uses available predictions at each stage. The wrong named code can be positive for binary detection while missing exact tag agreement. Unavailable predictions appear in a separate matrix column and in missing-positive and missing-negative counts. Report coverage alongside these rates. Undefined values are blank in CSV and n/a in charts. Missing token counts are excluded and counted separately. Time summaries cover returned replies, excluding inter-request pauses.

Use final adjudicated labels for the main tables. Compare with the saved pre-comparison first judgements to check sensitivity to reviewing the AI draft. Do not describe this as agreement between two independent human raters. State how the fictional answers, drafts and pilot calibration used AI assistance. Report any help received in the held-out review too.

## Reports

After all 120 replies are saved, run the following offline command.

```powershell
.\.venv\Scripts\python.exe -m evaluation.heldout --report
```

The root folder is Documents / ConceptForge Evidence / Week 6.3 / Assessment under the home directory. The log is heldout.json. The SQLite file coordinates writers. Pilot results go to pilot_report and held-out results to test_report. Repeating a report refreshes generated files without altering source evidence.

| Output | Contents |
|---|---|
| scores.csv | Per-strategy metrics before and after validation |
| first_pass_scores.csv | Test only, same metrics against the original first-pass decisions |
| concepts.csv | Metrics for each topic with support counts |
| paired.csv | Cases where both, neither or only one strategy matched both labels. The difference is right minus left as a proportion |
| decisions.csv | Case-level expected and observed labels, issues and feedback changes |
| confusion.csv | Reference rows and predicted columns for both outputs |
| resources.csv | Validation failures, service errors, tokens and median response time |
| analysis.json | Full local record, including raw text, prompts, validated feedback and score tables |
| PNG and PDF figures | Agreement, binary detection, resources and two sets of confusion matrices |

Keep raw JSON private. Check for model version warnings. Review explanations separately for accuracy, relevance and the usefulness of the next step. The tag is supplied as a candidate, so these results concern one defined misconception per question. The test probes new responses to familiar questions. A single reply per condition cannot measure run-to-run stability, and the synthetic sample cannot demonstrate improved learning in students.
