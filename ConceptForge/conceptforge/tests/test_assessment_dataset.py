import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from core.diagnosis_engine import diagnose
from evaluation import assessment_dataset as ds
from evaluation.compare_detective import TRIALS


class TestAssessmentDataset(unittest.TestCase):
    def setUp(self):
        self.rows, self.key, self.digest = ds.load()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.items = [r for r in self.rows if r["split"] == "pilot"]
        self.row = self.items[0]

    def read(self):
        return ds.read_state(self.folder, self.items, self.key, self.digest)

    def complete(self, disagree=False):
        for row in self.items:
            label = ds.decision(row, *ds.pair(self.key[row["id"]]))
            if disagree and row is self.row:
                label = ds.decision(row, "uncertain" if label["correctness"] != "uncertain" else "correct", "NONE")
            ds.save(self.folder, self.items, self.key, self.read(), row["id"], label)
        return self.read()

    def test_stratified_question_coverage(self):
        for split, amount in ds.SPLITS.items():
            items = ds.inputs(self.rows, split)
            self.assertEqual(len(items), 10 * amount)
            self.assertEqual(Counter(x["question_id"] for x in items),
                             {f"{code}-{i}": amount for code in ds.CODES for i in [1, 2]})

    def test_no_verbatim_week51_trials(self):
        self.assertFalse({r["answer"] for r in self.rows} & {v[3] for v in TRIALS.values()})

    def test_each_concept_has_positive_and_negative_controls(self):
        for code in ds.CODES:
            labels = {ds.pair(self.key[r["id"]]) for r in self.rows
                      if r["split"] == "test" and r["question_id"].startswith(code)}
            self.assertIn(("incorrect", code), labels)
            self.assertIn(("incorrect", "NONE"), labels)
            self.assertIn(("uncertain", "NONE"), labels)
            self.assertIn(("correct", "NONE"), labels)

    def test_reject_duplicate_and_leaky_input(self):
        for changes in ({"answer": "  " + self.rows[1]["answer"].upper()}, {"expected": "correct"},
                        {"question_id": "M06-2"}, {"split": "mixed"}, {"id": self.rows[1]["id"]}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                ds.validate([{**self.rows[0], **changes}] + self.rows[1:], self.key)

    def test_label_constraints(self):
        for verdict, tag in [("correct", self.row["question_id"][:3]), ("incorrect", "M99"),
                             ("uncertain", self.row["question_id"][:3]), ("sound", "NONE")]:
            with self.assertRaises(ValueError):
                ds.decision(self.row, verdict, tag)

    def test_inputs_reach_real_prompt_builder_without_labels(self):
        calls = []
        def dummy(prompt, schema):
            calls.append(prompt)
            return dict(correctness="uncertain", misconception_id="NONE", evidence="",
                        final_value="", confidence="low", feedback="Explain the method.")
        for split in ds.SPLITS:
            for item in ds.inputs(self.rows, split):
                self.assertEqual(set(item), {"id", "question_id", "answer"})
                code, idx = item["question_id"].split("-")
                result = diagnose(code, int(idx)-1, item["answer"], generator=dummy, model="offline")
                self.assertEqual(json.loads(result["prompt"].splitlines()[-1]), {"student_answer": item["answer"]})
                self.assertNotIn(item["id"], result["prompt"])
                self.assertNotIn(self.key[item["id"]]["rationale"], result["prompt"])
        self.assertEqual(len(calls), 50)

    def test_preview_has_no_files_or_requests(self):
        with patch.object(ds, "directory", return_value=self.folder), patch("builtins.print"):
            ds.main()
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_resume_and_reject_stale_writes(self):
        state = self.read()
        label = ds.decision(self.row, "incorrect", "NONE", "Other error")
        ds.save(self.folder, self.items, self.key, state, self.row["id"], label)
        self.assertEqual(self.read()["first"][self.row["id"]], label)
        with self.assertRaises(ValueError):
            ds.save(self.folder, self.items, self.key, state, self.row["id"], label)
        with self.assertRaises(ValueError):
            ds.read_state(self.folder, self.items, self.key, "changed")

    def test_incomplete_and_conflicting_reviews_cannot_be_finalised(self):
        with self.assertRaises(ValueError):
            ds.finalise(self.folder, self.items, self.key, self.read())
        state = self.complete(True)
        with self.assertRaises(ValueError):
            ds.finalise(self.folder, self.items, self.key, state)
        with self.assertRaises(ValueError):
            ds.save(self.folder, self.items, self.key, state, self.row["id"],
                    ds.decision(self.row, "uncertain", "NONE"))

    def test_first_pass_retained_and_final_protected(self):
        state = self.complete(True)
        cid = self.row["id"]
        label = ds.decision(self.row, *ds.pair(self.key[cid]), "Rechecked the supplied question.")
        ds.save(self.folder, self.items, self.key, state, cid, label)
        updated = self.read()
        self.assertEqual(updated["first"], state["first"])
        ds.finalise(self.folder, self.items, self.key, updated)
        self.assertTrue(ds.verify_final(self.folder, updated, self.items, self.key))
        with self.assertRaises(FileExistsError):
            ds.finalise(self.folder, self.items, self.key, updated)
        with self.assertRaises(ValueError):
            ds.save(self.folder, self.items, self.key, updated, cid, label)

    def test_changed_final_labels_detected(self):
        state = self.complete()
        ds.finalise(self.folder, self.items, self.key, state)
        path = self.folder / "pilot_final.json"
        final = ds.read_json(path)
        final["labels"].pop(self.row["id"])
        ds.write_json(path, final)
        with self.assertRaises(ValueError):
            ds.verify_final(self.folder, state, self.items, self.key)
