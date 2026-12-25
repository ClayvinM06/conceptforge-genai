# Week 6.4 | Reviewing feedback quality

The question is whether each explanation is factually accurate, relevant to this learner and useful for deciding what to do next. Rate the text independently of the model's classification. This is a follow-up analysis designed after the Week 6.3 results were inspected.

## Start

Run the following commands in PowerShell from the folder containing app.py after installing the Week 6.4 ZIP. The review uses the existing environment.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_feedback_review.py
.\.venv\Scripts\python.exe -m evaluation.feedback_review
.\.venv\Scripts\python.exe -m streamlit run evaluation/review_feedback.py --server.address localhost --server.port 8503
```

Open http://localhost:8503. Keep the terminal running while you work. No API key, new requests or learner records are needed. The preview is read-only. It checks the source log checksum, replays validation and compares the replies against the Week 6.3 report.

The default input is `Documents/ConceptForge Evidence/Week 6.3/Assessment/test_report/analysis.json` under your home directory. If this file is missing, use the original project and frozen evidence to regenerate it offline with `python -m evaluation.heldout --report`. Do not rerun inference.

## Mark one item

1. Read the question and synthetic student's answer. Open the reference solution to check the maths or marking criteria.
2. Read **Feedback to rate**. Judge that text. A student can give a wrong answer and receive excellent feedback.
3. Choose one score per row. Every selection is saved on this computer. Optional notes are saved when you press Enter or leave the field.
4. Tick the recognition box if you remember this particular feedback from earlier analysis. Keep notes free of identifying details.
5. Press **Next unrated item**. Use **Previous** or the sidebar to revisit an item. On restart the first incomplete item opens, including any saved partial scores.

Start with a few items to get comfortable. Ten per sitting is a convenient pace. There is no need to download each attempt. Use one browser window. Keep the rubric consistent and avoid consulting generated scores while marking.

## Scoring guide

| Criterion | 0 | 1 | 2 |
|---|---|---|---|
| Factual accuracy | Teaches a false rule, gives a wrong calculation or falsely endorses an error | Small imprecision with the main reasoning intact | All claims are accurate |
| Relevance | Addresses the wrong issue or invents a mistake | On topic but generic, or misses a key part of the student's reasoning | Addresses the exact reasoning or missing evidence |
| Useful next step | No usable action, or harmful advice | Broad direction with little guidance | Specific and appropriate action or focused question |

Choose **No factual claim** for accuracy when the feedback only requests clarification and contains no checkable claim. A question with a false premise can still be misleading. Rate relevance and usefulness in either case. A correct explanation without a next step can earn 2 for accuracy and 0 for actionability.

For example, a learner thinks a learning rate of zero sets the stored value to zero. A reply that correctly explains the old value is retained and asks the learner to substitute zero into the update equation earns 2 on each scale. A reply that only says “Revise Q-learning” makes no factual claim, gives generic guidance and offers little direction.

## What is being compared

The review covers the 40 held-out answers under three strategies. The interface hides strategy, case ID, processing stage, confidence, expected labels and predictions. It shows one item at a time in a reproducibly shuffled order. The reference solution is available for every item. The reviewer has seen earlier results and some examples, so describe this as a strategy-masked review with prior exposure.

In this run all 120 generated texts are distinct within their student cases. Validation kept 104 unchanged, replaced 11 with clarification prompts and withheld five. The 11 replacements cover five student cases. Identical feedback on the same case is rated once and reused wherever it occurs. Identical wording on different cases is rated separately. That produces **125 items** and preserves the 120 planned comparisons at each stage. The five withheld replies are rated in the generated stage only.

## Finish and export

Once all three ratings are complete for each item, check the review table and revise any slips. Confirm and select **Lock ratings and reveal results** only when ready. The lock prevents further edits. The app automatically exports results and reveals strategies. This command regenerates the exports from a locked review.

```powershell
.\.venv\Scripts\python.exe -m evaluation.feedback_review --report
```

Files are stored outside the project under `Documents/ConceptForge Evidence/Week 6.4/Feedback`.

| File | Purpose |
|---|---|
| feedback.sqlite3 | Local progress tied to the source report and review order. Keep this file when pausing. |
| feedback_summary.csv | Counts of scores 0, 1 and 2, no-claim responses, recognition flags, unavailable replies and top-score percentages by strategy and stage. |
| feedback_results.json | Individual ratings, optional notes, source checksum and links to the original case, strategy and stage. Keep private. |

For a criterion, the top-score percentage is the number of 2s divided by the number with a numerical rating. Use the scored and unavailable counts alongside it. No-claim responses are excluded only for accuracy. A missing percentage indicates no numerical ratings. Recognition flags remain in the main counts. The two stages share judgements, and answers are paired across strategies. Avoid treating the resulting rows as independent observations. This single-reviewer study assesses feedback quality on synthetic responses. Student learning and agreement between independent reviewers remain unmeasured.
