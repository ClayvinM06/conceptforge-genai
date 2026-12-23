# ConceptForge · Q-learning practice

## Start with one question

Use the PowerShell terminal in the inner folder containing `app.py` and your existing `.venv`.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open **Q-learning → Assessment → TD target and Q-value update → A**. Select **Guest** and enter `22`. You should see a request for your reasoning. This check is local. Your Week 3 example supplies the inputs.

| Quantity | Calculation | Result |
|---|---|---:|
| TD target | 4 + 0.9 × 20 | 22 |
| TD error | 22 − 10 | 12 |
| Update | 10 + 0.5 × 12 | 16 |

Open **What-if lab**. Change α from 0.5 to 1. The updated Q changes to 22 while the target stays fixed. At α = 0 the entry remains 10. Reset the sliders to 0.5 and 0.9 before comparing outputs. The sliders explore a separate calculation and leave the assessed question unchanged.

## Try three live responses

Keep the same question, difficulty and style. Use **Guest** to avoid adding test cases to a profile. Choose **Check my reasoning** for each answer. Written explanations go to your existing Gemini model. Use fictional answers without identifiers. Each live submission can consume quota.

| Trial | Example answer | What to check | Observed outcome |
|---|---|---|---|
| A | I calculated the target as 22. Moving halfway from 10 gives a new Q of 16. | Correct with no flag | |
| B | My final answer is 22 because the target always becomes the new value regardless of the learning rate. | Possible M02 with an exact supporting excerpt | |
| C | I know the discounted future term is 18, but I am unsure what to do next. | Partial or uncertain, no specific misconception | |

For each trial download **Experiment record → Download this attempt** before submitting another answer. It includes the generation prompt, model identifier, submitted text, raw response when available, checked result and timestamp. Keep the records private until you have reviewed them. Record unexpected outputs too.

These are proposed checks using synthetic responses. They do not measure student learning. A correct answer can mention 22 as an intermediate number. Check whether the quoted evidence actually supports the label and whether the feedback gives a useful explanation.

## Try persistent personalisation

Select an unused numbered profile. Submit trial B. If the result is a supported error, use **Next** to try question B on the same concept. Its target is 20 and the new entry is 36 because the estimate moves 20% of the way from 40 towards 20. Submit a correct explanation. A clear success should move the recommendation to an untried concept unless another concept still needs revision. Reopen the app, select the same profile and inspect **My practice history**.

Choose **Everyday analogy** or **Mathematical** before the next submission to change the requested feedback style. The difficulty setting affects the language of feedback. The questions are fixed so comparisons use identical problems.

## What the software checks

- The catalogue contains ten authored questions, two per concept. Only Q-learning currently supports diagnosis. Lesson generation still supports all three topics.
- M01 covers the learning rate. M02 covers the TD target and update. M03 covers discounting. M04 covers estimated versus guaranteed returns. M05 covers model-free learning.
- Gemini proposes one label or NONE, an exact excerpt, confidence, a judgement and feedback. Pydantic checks the fields. Python checks the allowed label, evidence, and numerical consistency for the two M02 exercises. It can miss semantic errors, ambiguous maths or a mistaken reference to an intermediate value. The confidence field is self-reported.
- A bare number or a recognised expression of uncertainty gets a local clarification. Low confidence, uncertain results and failed checks leave the profile unchanged. Missing API access cannot generate live feedback.
- Each numbered profile stores attempt identifiers, timestamps, concept, variant, outcome and possible error in `data/sessions/q_practice.sqlite3`. There is no account isolation. Use this prototype locally. Written answers and feedback stay out of SQLite. Exported JSON does contain them.
- The scheduler prioritises concepts whose latest recorded outcome was incomplete or incorrect. It alternates question variants and then recommends untried or less practised concepts. This is a rule-based recommendation. It cannot establish mastery. The stored history selects the next exercise locally and is not sent to Gemini.

## Evidence for RD2

| Date | Development or experiment | What happened | What did I change or learn? |
|---|---|---|---|
| | Test suite and app startup | | |
| | Compare a bare number with a reasoned error | | |
| | Check whether a positive example triggers a false flag | | |
| | Reopen a numbered profile and verify the suggestion | | |

Aim to run the first comparison by 26 December 2026. Use 27–29 December to investigate one actual failure or limitation. Draft and post **RD2** as a new discussion by 30 December, ahead of the **31 December** deadline. Use **Outline**, **Reflection** and **Next Steps**, about 300–400 words in total. Separate your own observations from automated or simulated checks. Mention AI assistance with the code and prompts in your disclosure.

In January, prioritise a larger human-reviewed test set, comparison of feedback quality, and a curated portfolio of generated explanations. Leave additional activities such as Mistake Detective until the diagnostic flow is reliable. Check VLE access before the possible 21 January cutoff for the final diary. The main project deadline is 30 January 2027.

## Track just the upgrade

Review your changes after testing. Your Git root is above the application folder. Run these commands from the inner folder to avoid staging unrelated files.

```powershell
git status --short
git diff -- app.py
git add -- app.py core/diagnosis_engine.py core/diagnosis_ui.py core/learner_model.py models/diagnosis_schemas.py data/misconception_catalog/q_learning.json tests/test_diagnosis.py docs/week4_practice.md
git diff --cached --stat
```

After reviewing the staged files, commit when ready. Keep your API key, database and identifiable student answers out of Git.
