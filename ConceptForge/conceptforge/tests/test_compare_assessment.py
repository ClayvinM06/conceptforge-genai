import io
import json
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from evaluation import assessment_dataset as ds
from evaluation import compare_assessment as pilot
from evaluation.assessment_prompts import ARMS, STRUCTURE, plan


def reply(**changes):
    return json.dumps(dict(dict(correctness="uncertain", evidence="", misconception_id="NONE",
                                confidence="low", final_value="", feedback="Could you show your method?"),
                           **changes))


class TestPromptPilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        loc = patch.object(ds, "directory", return_value=Path(tmp.name) / "Week 6.1" / "Assessment")
        self.addCleanup(loc.stop)
        self.folder = loc.start().return_value
        self.out = pilot.directory()
        self.rows, self.key, self.digest = ds.load()
        self.items = [r for r in self.rows if r["split"] == "pilot"]
        self.jobs = plan(self.rows)
        self.sent = []
        self.failure = None
        self.text = reply()

    def lock_labels(self, change=False):
        first = {r["id"]: ds.decision(r, *ds.pair(self.key[r["id"]]), note="PRIVATE REVIEW")
                 for r in self.items}
        state = dict(dataset=self.digest, split="pilot", first=first, resolved={})
        if change:
            cid = self.items[0]["id"]
            self.assertEqual(first[cid]["correctness"], "incorrect")
            first[cid] = ds.decision(self.items[0], "uncertain", "NONE")
            state["resolved"][cid] = ds.decision(self.items[0], "partially_correct", "NONE", "PRIVATE REVIEW")
        ds.write_json(self.folder / "pilot_review.json", state)
        ds.finalise(self.folder, self.items, self.key, state)
        return pilot.prepare()

    @contextmanager
    def client(self, model):
        def send(prompt):
            self.sent.append(prompt)
            if self.failure == len(self.sent):
                err = RuntimeError("PRIVATE SERVICE DETAIL")
                err.code = 503
                raise err
            return dict(text=self.text, model_version="fake")
        yield send

    def execute(self, prepared, limit=30, model="mock"):
        with redirect_stdout(io.StringIO()):
            return pilot.run(self.out, prepared, model, "test", limit, 0, self.client)

    def test_paired_pilot_only(self):
        self.assertEqual(len(self.jobs), 30)
        for r in self.items:
            self.assertEqual(sorted(j["arm"] for j in self.jobs if j["case"] == r["id"]), sorted(ARMS))
        self.assertFalse({r["id"] for r in self.rows if r["split"] == "test"} &
                         {j["case"] for j in self.jobs})
        self.assertEqual({j["arm"] for j in self.jobs[::3]}, set(ARMS))
        self.assertEqual(self.jobs, plan(self.rows))

    def test_prompt_conditions_and_isolation(self):
        for job in self.jobs:
            lines = job["prompt"].splitlines()
            payload = json.loads(lines[-1])
            context = json.loads(lines[-2])
            row = next(r for r in self.items if r["id"] == job["case"])
            self.assertEqual(payload, {"student_answer": row["answer"]})
            expected = {"question", "eligible_misconception", "givens"}
            if job["arm"] == "C":
                expected.update(["reference", "marking_criteria"])
                self.assertEqual(context["reference"], ds.context(row["question_id"])["reference"])
            self.assertEqual(set(context), expected)
            self.assertEqual(STRUCTURE in job["prompt"], job["arm"] in ("B", "C"))
            self.assertNotIn(job["case"], job["prompt"])
            self.assertNotIn(self.key[job["case"]]["rationale"], job["prompt"])

    def test_unfinalised_pilot_is_blocked(self):
        with self.assertRaises(ValueError):
            pilot.prepare()
        self.assertFalse(self.out.exists())

    def test_scores_use_resolution_instead_of_draft(self):
        jobs, labels, _ = self.lock_labels(change=True)
        self.assertEqual(ds.pair(labels[jobs[0]["case"]]), ("partially_correct", "NONE"))
        self.assertNotIn("PRIVATE REVIEW", json.dumps([jobs, labels]))

    def test_preview_stays_offline(self):
        self.lock_labels()
        with patch("sys.argv", ["compare_assessment"]), patch.object(pilot, "run") as run:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(pilot.main(), 0)
            run.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_reject_modified_labels(self):
        self.lock_labels()
        path = self.folder / "pilot_final.json"
        data = ds.read_json(path)
        data["labels"].clear()
        ds.write_json(path, data)
        with self.assertRaises(ValueError):
            pilot.prepare()

    def test_validation_failure_is_not_uncertainty_credit(self):
        job = next(j for j in self.jobs if j["case"] == "W6-027" and j["arm"] == "A")
        event = dict(job, **pilot.evaluate(job, reply(correctness="correct", confidence="high",
                                                        evidence="a completely invented quote")))
        self.assertEqual(event["status"], "invalid")
        self.assertIsNone(event["validated"])
        self.assertEqual(event["raw"]["correctness"], "correct")
        score = pilot.score([event], self.key)["A"]
        self.assertEqual(score["validated"]["joint"], 0)
        self.assertEqual(score["completed"], 1)

    def test_report_raw_and_validated_separately(self):
        job = next(j for j in self.jobs if j["case"] == "W6-027" and j["arm"] == "A")
        event = dict(job, **pilot.evaluate(job, reply(correctness="incorrect")))
        self.assertEqual(event["review"], "low_confidence")
        score = pilot.score([event], self.key)["A"]
        self.assertEqual(score["raw"]["joint"], 0)
        self.assertEqual(score["validated"]["joint"], 1)

    def test_number_needs_verified_update(self):
        job = next(j for j in self.jobs if j["case"] == "W6-045")
        result = pilot.evaluate(job, reply(correctness="correct", confidence="high",
                                          evidence="an updated Q of 36", final_value="20"))
        self.assertEqual(result["status"], "invalid")

    def test_batch_resume_and_no_duplicate_completions(self):
        prepared = self.lock_labels()
        self.assertEqual(self.execute(prepared, 3), 0)
        self.assertEqual(len(self.sent), 3)
        self.execute(prepared)
        self.execute(prepared)
        self.assertEqual(self.sent, [j["prompt"] for j in self.jobs])
        record = ds.read_json(self.out / "pilot.json")
        self.assertEqual(len(record["attempts"]), 30)
        for arm in ARMS:
            self.assertEqual(record["summary"][arm]["completed"], 10)
        self.assertNotIn("PRIVATE REVIEW", json.dumps(record))

    def test_failure_retained_and_only_pending_retried(self):
        prepared = self.lock_labels()
        self.failure = 2
        self.assertEqual(self.execute(prepared), 1)
        self.assertEqual(len(self.sent), 2)
        self.execute(prepared)
        self.assertEqual(self.sent[1], self.sent[2])
        self.assertEqual(len(self.sent), 31)
        record = ds.read_json(self.out / "pilot.json")
        failed = record["attempts"][1]
        self.assertEqual(failed["issue"], "CF-503")
        self.assertNotIn("PRIVATE SERVICE DETAIL", json.dumps(record))
        self.assertEqual(record["summary"][failed["arm"]]["request_errors"], 1)
        self.assertEqual(record["summary"][failed["arm"]]["completed"], 10)

    def test_malformed_reply_counted_once(self):
        prepared = self.lock_labels()
        self.text = "{broken"
        self.execute(prepared, 1)
        self.execute(prepared, 1)
        self.assertNotEqual(*self.sent)
        record = ds.read_json(self.out / "pilot.json")
        self.assertEqual(record["attempts"][0]["text"], self.text)
        self.assertEqual(record["attempts"][0]["status"], "invalid")

    def test_no_mixing_model_or_prompt_versions(self):
        prepared = self.lock_labels()
        self.execute(prepared, 1)
        with self.assertRaises(ValueError):
            self.execute(prepared, model="other")
        with self.assertRaises(ValueError):
            self.execute((prepared[0], prepared[1], "changed"))
        self.assertEqual(len(self.sent), 1)
