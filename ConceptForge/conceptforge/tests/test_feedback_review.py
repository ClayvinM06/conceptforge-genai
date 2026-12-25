import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation import feedback_review as review
from evaluation import heldout, assessment_dataset as ds


def example():
    cases = {cid: dict(question_id="M01-1", answer="Student " + cid)
             for cid in ("one", "two")}
    replies = []
    for case in cases:
        for arm in "ABC":
            raw = dict(feedback="Reply " + arm)
            final = raw
            if case == "one":
                final = None if arm == "A" else dict(feedback="Explain your choice.")
            replies.append(dict(case=case, arm=arm, raw=raw, validated=final,
                                issue="CF-V-QUOTE" if final is None else ""))
    return review.plan(cases, replies, "example")


def report():
    rows, _, digest = ds.load()
    jobs = heldout.test_plan(rows)
    labels = {j["case"]: dict(correctness="uncertain", misconception_id="NONE") for j in jobs}
    text = json.dumps(dict(correctness="uncertain", misconception_id="NONE", evidence="",
                           confidence="low", final_value="", feedback="Could you explain further?"))
    events = [dict(jobs[0], status="request_error", issue="CF-503")]
    events.extend(dict(job, status="returned", text=text) for job in jobs)
    results, _ = heldout.replay(events, jobs, labels)
    metadata = dict(dataset=digest, model=heldout.MODEL, checksum=ds.fingerprint(events),
                    validator=heldout.pilot.engine.VERSION, protocol=heldout.PROTOCOL,
                    plan=heldout.PLAN_HASH, labels=labels)
    return dict(study="Held-out", metadata=metadata, attempts=results)


class FeedbackReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "Reviewer #1"
        self.study = example()
        self.start = review.initial(self.study)
        self.good = dict(review.EMPTY, accuracy=2, relevance=1, actionability=0)

    def test_preview_reads_only_and_replays_120_despite_retry(self):
        path = self.folder.parent / "analysis.json"
        ds.write_json(path, report())
        before = path.read_bytes()
        study = review.load(path)
        self.assertEqual(len(study["links"]), 240)
        self.assertEqual(len(study["items"]), 80)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(review.read(self.folder, study), review.initial(study))
        self.assertFalse(self.folder.exists())

    def test_rejects_mismatched_results_and_incomplete_logs(self):
        data = report()
        for change in ("raw", "text", "partial", "pilot"):
            trial = copy.deepcopy(data)
            if change == "raw":
                trial["attempts"][1]["raw"]["feedback"] = "Edited"
            elif change == "text":
                trial["attempts"][1]["text"] = "{}"
            elif change == "partial":
                trial["attempts"].pop()
            else:
                trial["study"] = "Pilot"
            with self.assertRaises(ValueError):
                review.verify_report(trial)

    def test_deterministic_order_and_distinct_contexts(self):
        self.assertEqual(self.study, example())
        self.assertEqual(len(self.study["items"]), 7)
        refs = { (r["case"], r["arm"], r["stage"]): r["number"] for r in self.study["links"]}
        self.assertIsNone(refs["one", "A", "validated"])
        self.assertEqual(refs["one", "B", "validated"], refs["one", "C", "validated"])
        self.assertNotEqual(refs["one", "A", "raw"], refs["two", "A", "raw"])
        self.assertEqual(refs["two", "A", "raw"], refs["two", "A", "validated"])

    def test_partial_save_resume_and_edit(self):
        draft = dict(review.EMPTY, accuracy="NA", note="Question only")
        state = review.update(self.folder, self.study, self.start, "1", draft)
        self.assertEqual(state, review.read(self.folder, self.study))
        self.assertIn("1", review.pending(self.study, state))
        state = review.update(self.folder, self.study, state, "1", self.good)
        self.assertNotIn("1", review.pending(self.study, state))
        self.assertEqual(self.start["marks"], {})

    def test_boundaries(self):
        for bad in (dict(relevance="NA"), dict(accuracy=True), dict(accuracy=3),
                    dict(note="X"*501), dict(actionability=-1), dict(extra=0)):
            with self.assertRaises(ValueError):
                review.validate(dict(self.good, **bad))

    def test_prevent_overwrite_and_rebinding(self):
        review.update(self.folder, self.study, self.start, "1", self.good)
        with self.assertRaises(ValueError):
            review.update(self.folder, self.study, self.start, "2", self.good)
        with self.assertRaises(ValueError):
            review.read(self.folder, dict(self.study, signature="changed"))

    def test_no_lock_or_reveal_while_incomplete(self):
        with self.assertRaises(ValueError):
            review.update(self.folder, self.study, self.start, lock=True)
        with self.assertRaises(ValueError):
            review.export(self.folder, self.study, self.start)
        self.assertFalse(self.folder.exists())

    def test_lock_export_and_denominators(self):
        state = self.start
        for i, item in self.study["items"].items():
            mark = self.good if item["feedback"] != "Explain your choice." else dict(
                self.good, accuracy="NA", recognised=True)
            state = review.update(self.folder, self.study, state, i, mark)
        with self.assertRaises(ValueError):
            review.results(self.study, state)
        state = review.update(self.folder, self.study, state, lock=True)
        with self.assertRaises(ValueError):
            review.update(self.folder, self.study, state, "1", self.good)
        rows = review.export(self.folder, self.study, state)
        self.assertEqual(len(rows), 18)
        validated = {(r["arm"], r["criterion"]): r for r in rows if r["stage"] == "validated"}
        self.assertEqual(validated["A", "accuracy"]["unavailable"], 1)
        self.assertEqual(validated["B", "accuracy"]["no_claim"], 1)
        self.assertEqual(validated["B", "accuracy"]["top_percent"], 100)
        self.assertEqual(validated["C", "relevance"]["scored"], 2)
        self.assertEqual(validated["C", "actionability"]["recognised"], 1)
        self.assertEqual(len(ds.read_json(self.folder / "feedback_results.json")["rows"]), 12)
        with (self.folder / "feedback_summary.csv").open(encoding="utf-8-sig") as file:
            self.assertEqual(len(list(csv.DictReader(file))), 18)

    def test_ui_keeps_strategy_hidden_and_resumes(self):
        from streamlit.testing.v1 import AppTest
        script = str(ds.HERE / "review_feedback.py")
        with patch.object(review, "load", return_value=self.study), patch.object(
                review, "directory", return_value=self.folder):
            app = AppTest.from_file(script, default_timeout=10).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.dataframe)
            self.assertEqual([x.value for x in app.radio], [None]*3)
            app.radio[0].set_value("NA").run()
            app = AppTest.from_file(script, default_timeout=10).run()
            self.assertEqual(app.radio[0].value, "NA")
            self.assertFalse(app.error)
            self.assertFalse((self.folder / "feedback_summary.csv").exists())
