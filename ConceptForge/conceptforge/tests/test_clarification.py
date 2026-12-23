import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from core.diagnosis_engine import diagnose
from core.learner_model import history, remember
from models.diagnosis_schemas import Diagnosis


def run_case(variant=0, code="M02", **changes):
    raw = dict(correctness="incorrect", misconception_id="NONE", evidence="",
               final_value="", confidence="high", feedback="Your answer is off-topic. Try again.")
    raw.update(changes)
    return diagnose(code, variant, "Neural networks use backpropagation to calculate gradients.",
                    generator=Mock(return_value=Diagnosis.model_validate(raw)), model="offline")


class TestClarification(unittest.TestCase):
    def test_conflicting_verdict_is_preserved_and_clarified(self):
        item = run_case()
        self.assertEqual(item["model_response"]["correctness"], "incorrect")
        self.assertEqual(item["diagnosis"]["correctness"], "uncertain")
        self.assertEqual(item["diagnosis"]["misconception_id"], "NONE")
        self.assertEqual(item["review_reason"], "off_topic_clarification")
        self.assertFalse(item["validation_issue"])
        self.assertIn("TD target", item["diagnosis"]["feedback"])
        self.assertNotIn("Try again", item["diagnosis"]["feedback"])
        self.assertIsNone(item["numeric_match"])

    def test_unchanged_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "test.sqlite3"
            self.assertFalse(remember("Learner 1", run_case(), database))
            self.assertEqual(history("Learner 1", database), {})

    def test_other_exercises_use_their_own_question(self):
        self.assertIn("reward 10", run_case(1)["diagnosis"]["feedback"])
        record = run_case(code="M04")
        self.assertIn(record["task"]["prompt"], record["diagnosis"]["feedback"])

    def test_missing_evidence_other_reasons(self):
        for changes in (dict(feedback="Wrong."), dict(misconception_id="M02"),
                        dict(correctness="correct"), dict(final_value="22"),
                        dict(evidence="Words that were never submitted.")):
            with self.subTest(changes=changes):
                self.assertEqual(run_case(**changes)["validation_issue"], "CF-V-QUOTE")

    def test_normal_uncertainty(self):
        result = run_case(correctness="uncertain", confidence="low")
        self.assertFalse(result["validation_issue"])
        self.assertEqual(result["review_reason"], "insufficient_evidence")
