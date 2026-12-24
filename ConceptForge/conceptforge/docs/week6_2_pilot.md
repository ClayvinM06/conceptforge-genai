# Week 6.2 — Comparing prompts on the Assessment pilot

## Research question

For the same ten fictional Q-learning responses, how do explicit marking instructions and question-specific reference material affect agreement with the reviewed labels? This runner evaluates the Assessment task. It uses no Detective cases, learner profiles or held-out responses in requests.

## Design

| Condition | Information given to the model |
|---|---|
| A · Basic | A short instruction, question, givens, relevant misconception definition, student response and common response contract |
| B · Structured | Everything in A plus a four-step marking procedure, including guidance for incomplete answers and uncertainty |
| C · Structured with reference | Everything in B plus the exercise's reference solution and marking criteria |

The eligible misconception definition appears in every condition so the model can interpret the code. All three use the same structured JSON schema. The experimental difference between A and B is the marking procedure. C adds two resources together, so this pilot cannot isolate their individual effects. The task measures evidence for a specific misconception within a known exercise. It does not measure unrestricted choice among five diagnoses.

Each case receives all three prompts. The order rotates through six permutations to reduce position effects. Each request starts independently. There is one planned reply per case and condition, with a five-second pause between requests in the same invocation. The runner requests beginner-level plain English, uses the configured Gemini model, temperature 0.2 and a 90-second SDK timeout. Automatic SDK retries are disabled. The model name, available served version, SDK version, settings, prompt, response text and timing are saved. Review warnings about multiple served model versions before interpreting results.

The runner checks the Week 6.1 dataset and frozen pilot files before starting. Only the ten final pilot judgements are used for scoring. The full dataset is read locally to verify its fingerprint. No review notes, draft rationales, expected labels, case IDs or held-out examples are sent to Gemini.

## Running the pilot

From the inner project folder containing app.py, start with the local checks. The review interface can be closed.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m evaluation.compare_assessment
.\.venv\Scripts\python.exe -m evaluation.compare_assessment --show W6-006
```

The last command shows the three prompts for a pilot case without making a request. The default preview also reads progress if a pilot exists.

The following command makes up to three live requests using your existing .env configuration. These may consume quota or incur charges. On a fresh run, the three requests cover W6-006 once under each condition.

```powershell
.\.venv\Scripts\python.exe -m evaluation.compare_assessment --run --limit 3
```

Check the output for invalid replies and service errors. A code such as CF-V-QUOTE means a returned quotation failed validation. Investigate widespread validation errors before spending more quota. Avoid changing prompts or discarding individual unfavourable responses midway through the pilot.

To complete the remaining jobs or resume after a service error, use the same command without the limit. To work in smaller batches, keep the limit. The limit counts new requests within one invocation, including a failed attempt.

```powershell
.\.venv\Scripts\python.exe -m evaluation.compare_assessment --run
```

The runner stops on a request failure and retains its diagnostic code. Wait for the service or quota to recover before retrying. Running again starts at the first job without a saved reply. A completed pilot does not issue further requests. A crash or interruption during an in-flight call can leave a request without a saved result. Check status before resuming. Keep the model, SDK, dataset, scoring code and prompts unchanged across one run.

## Evidence and interpretation

The local record is stored under Documents / ConceptForge Evidence / Week 6.2 / Assessment / pilot_01 / pilot.json. The file is updated after each attempt. The adjacent SQLite file coordinates writers and contains no learner profile. The JSON includes synthetic responses, prompts and model outputs. Review before sharing and keep it outside Git. The review records and existing application files remain unchanged.

| Field | How to read it |
|---|---|
| attempts | Ordered log including request failures and their retried jobs |
| text and raw | Original answer text and parsed diagnosis before Python checks, where available |
| validated | Diagnosis after the application's existing checks. A failed check is recorded as invalid and receives no credit |
| issue and review | Failure codes and reasons for redirects, low-confidence fallback or uncertainty |
| completed | Returned replies including unusable ones. Request errors are counted separately |
| verdict, tag and joint | Counts matching correctness, misconception code or both, respectively |
| uncertain | Count of uncertain decisions in the relevant output stage |
| false_positives and false_negatives | Counts on usable predictions of a tag when NONE was expected or NONE when a tag was expected |

For the primary pilot comparison use raw joint matches divided by completed replies for each condition. Keep invalid JSON in the denominator. A schema-valid prediction may be rejected by application checks and still be included in raw agreement. Compare validated joint matches separately. Inspect low-confidence and off-topic redirects individually because Python can turn them into uncertain decisions. A malformed or rejected reply receives zero validated credit, even when uncertainty was expected. A return with no text is unusable. A failed network request is a separate reliability event. Only compare conditions once all three cover the same ten cases. Check tag counts by class because NONE is common.

The pilot used AI-assisted calibration, including the draft answer key and help reviewing disagreements. Report that assistance. The earlier 8/10 draft agreement belongs to calibration. It is not a Gemini score. Pilot outcomes are for development and cannot establish general accuracy, repeated-run stability or effects on student learning. Inspect feedback separately for factual accuracy, relevance and the usefulness of the next step. Freeze the evaluation protocol and independently mark the unseen responses before running any held-out comparison.
