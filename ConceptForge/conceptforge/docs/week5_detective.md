# Week 5 — Mistake Detective

Select **Q-learning → Mistake Detective**. Start in Guest mode for the fixed order. In Assessment, a numbered profile with a recent incomplete or incorrect concept can suggest a related first case. You may select any case manually. The difficulty setting changes the level requested for the optional Gemini feedback. The cases stay fixed for comparison.

## What to try first

1. Open Q1. The proposed solution contains one planted error. Identify the step and supply a correction. With step 3 selected, enter 22. Check that the step matches but the correction needs revision.
2. Enter 16 and check again. Both should match. The local calculation gives a TD target of 22 and a TD error of 12. The learning rate halves that error, so the Q-value increases from 10 to 16.
3. Optionally enter “The learning rate is one half, so I add half the gap between the old estimate and the target.” Ask Gemini for feedback once. Check whether the quoted words match your explanation and the follow-up relates to the rule you used. No grade depends on this reply.
4. Choose Q4 and repeat the exercise. The target is now below the old value. Does the same update rule work in both directions?
5. Try one conceptual case. Choose a correct replacement with an incorrect step and verify that the two checks are reported separately.

## Reference key for testing

The six examples are authored and intentionally flawed. They refer to single-step tabular Q-learning with non-terminal transitions. Read each line against the original givens. The two target cases reuse the Week 4 calculator, and the remaining cases have fixed answer keys.

| Case | Concept | Faulty step | Correct repair |
|---|---|---:|---|
| Q1 | M02 · Target and update | 3 | Store 16. The target is 22. |
| Q2 | M03 · Discount factor | 1 | Discounted future value = 0.5 × 12 = 6. The target and updated value are both 8. |
| Q3 | M01 · Learning rate | 3 | The other entries keep their current values. |
| Q4 | M02 · Target and update | 2 | Store 36. The target is 20 and the TD error is −20. |
| Q5 | M04 · Estimates | 2 | East is currently preferred, but the realised return may vary. |
| Q6 | M05 · Model-free learning | 1 | The sampled transition, parameters and existing estimates suffice. |

## Evaluation and privacy

- Python checks the step and the numeric or selected correction separately. A solved case means both match the key. Retries and looking at the solution are allowed. The session count includes repeat attempts at a case only once. It is a practice aid and cannot measure mastery.
- Assessment history can suggest a case. Detective never writes to the assessment table. Changing the topic, profile, difficulty or case clears the current result. The set of solved cases lasts for this Streamlit session, separately per profile.
- Local checks work without an API key in the configured project environment. Only the optional coaching button sends the case, choices, reference, difficulty and written reasoning to Gemini. The profile name and history are excluded. Use fictional answers without personal information.
- Gemini supplies a quotation, brief guidance and a follow-up question. Local checks verify a matching excerpt and simple format requirements. They cannot establish that the interpretation is factually correct. A failed request or rejected reply leaves the local outcome intact.
- Download each experiment **before** changing the inputs. Exports contain the reference key and may include the student's text, prompt and raw model reply, even for withheld feedback. Keep them private. The solution flag refers only to the current check. Record previous hints or retries separately.

## Review log

Use one row per attempt, including failed requests. Label the expected result before testing. Review the quote and whether the feedback addresses the reasoning. Keep model behaviour separate from local checks.

| Case | Expected step and repair | Observed checks | Hint or retry? | Exact quote? | Relevant guidance? | Notes |
|---|---|---|---|---|---|---|
| Q1 | | | | | | |
| Q2 | | | | | | |
| Q3 | | | | | | |
| Q4 | | | | | | |
| Q5 | | | | | | |
| Q6 | | | | | | |

To run the regression suite from the folder containing app.py, use PowerShell.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
