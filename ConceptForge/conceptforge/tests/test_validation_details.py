import unittest
from unittest.mock import Mock

from core.diagnosis_engine import diagnose
from core.learner_model import remember
from models.diagnosis_schemas import Diagnosis

ANSWER = "The target is 22. Moving halfway from 10 gives an updated Q-value of 16."


def attempt(answer=ANSWER, **fields):
    data = dict(correctness="correct", misconception_id="NONE", evidence=answer,
                confidence="high", final_value="16", feedback="The calculation is consistent.")
    data.update(fields)
    return diagnose("M02", 0, answer, generator=Mock(return_value=data), model="stub")


class TestValidationDetails(unittest.TestCase):
    def test_numeric_spelling(self):
        record = attempt(final_value="16.0")
        self.assertTrue(record["numeric_match"])
        self.assertEqual(record["model_response"]["final_value"], "16.0")
        self.assertEqual(record["diagnosis"]["final_value"], "16")

    def test_exact_quote_recovery(self):
        record = attempt(evidence='“The target is   22.”')
        self.assertEqual(record["diagnosis"]["evidence"], "The target is 22.")
        self.assertEqual(record["diagnosis"]["correctness"], "correct")

    def test_unmatched_quote(self):
        record = attempt(evidence="The answer is obvious.")
        self.assertEqual(record["validation_issue"], "CF-V-QUOTE")
        self.assertEqual(record["review_reason"], "inconsistent_output")
        self.assertFalse(remember("Learner 1", record))

    def test_target_is_still_rejected_as_final(self):
        record = attempt(final_value="22")
        self.assertEqual(record["validation_issue"], "CF-V-CONFLICT")
        self.assertEqual(record["diagnosis"]["correctness"], "uncertain")

    def test_unknown_label(self):
        self.assertEqual(attempt(misconception_id="M01")["validation_issue"], "CF-V-TOPIC")

    def test_absent_number(self):
        record = attempt(answer="The target is 22. I move halfway from 10.", final_value="")
        self.assertEqual(record["validation_issue"], "CF-V-UPDATE")

    def test_explicit_update_in_quoted_sentence(self):
        quote = "Adding this to the original Q-value gives an updated Q-value of 16."
        answer = ("The TD target is 22. I subtract the current Q-value of 10 to obtain a TD error of 12. "
                  "Multiplying this by the learning rate of 0.5 gives 6. " + quote)
        record = attempt(answer, final_value="", evidence=quote)
        self.assertTrue(record["numeric_match"])
        self.assertEqual(record["diagnosis"]["correctness"], "correct")
        self.assertEqual(record["diagnosis"]["final_value"], "16")
        self.assertEqual(record["model_response"]["final_value"], "")
        self.assertEqual(record["final_value_source"], "quoted_answer")
        self.assertEqual(record["review_reason"], "")
        self.assertEqual(attempt(final_value="")["final_value_source"], "quoted_answer")

    def test_second_exercise_uses_its_own_reference(self):
        answer = "I move 20% of the way from 40 to the target of 20. The new Q is 36.0."
        data = attempt(answer, final_value="")["model_response"]
        record = diagnose("M02", 1, answer, generator=Mock(return_value=data))
        self.assertTrue(record["numeric_match"])
        self.assertEqual(record["diagnosis"]["final_value"], "36.0")
        self.assertEqual(record["final_value_source"], "quoted_answer")

    def test_recovery_requires_matching_evidence(self):
        for quote in ("The target is 22.", "An invented updated Q-value of 16."):
            record = attempt(final_value="", evidence=quote)
            self.assertTrue(record["validation_issue"])
            self.assertIsNone(record["final_value_source"])

    def test_ambiguous_or_incorrect_updates_are_withheld(self):
        for answer in (
            "The target is 22. My final answer is 22. My new Q is 16.",
            "The target is 22. The updated Q is 16 or 22.",
            "The target is 22. I disagree that the new Q is 16.",
            "The target is 22. I am not sure the new Q is 16.",
            "The target is 22. The new Q is 16?",
            "The target is 22. The new Q is 22.",
            "The target is 22. The new Q is 16.000000000000001.",
            "The TD target is 16.",
            "The new Q is 16.",
        ):
            with self.subTest(answer=answer):
                record = attempt(answer, final_value="")
                self.assertEqual(record["validation_issue"], "CF-V-UPDATE")
                self.assertFalse(remember("Learner 1", record))

    def test_no_recovery_for_other_verdicts(self):
        for verdict in ("incorrect", "partially_correct", "uncertain"):
            record = attempt(final_value="", correctness=verdict)
            self.assertIsNone(record["numeric_match"])
            self.assertEqual(record["diagnosis"]["correctness"], verdict)
        self.assertIsNone(attempt(final_value="", confidence="low")["numeric_match"])
        self.assertEqual(attempt()["final_value_source"], "model")

    def test_no_rounding(self):
        value = "16.000000000000001"
        self.assertEqual(attempt(final_value=value)["validation_issue"], "CF-V-NUMBER")
        record = attempt(answer=ANSWER[:-3]+value+".", final_value=value)
        self.assertIsNone(record["numeric_match"])
        self.assertEqual(record["validation_issue"], "CF-V-UPDATE")

    def test_schema_failure_does_not_disclose_raw_input(self):
        def bad_model(prompt, schema):
            return Diagnosis.model_validate({"confidence": "private string", "extra": "private"})
        record = diagnose("M02", 0, ANSWER, generator=bad_model, model="stub")
        self.assertEqual(record["validation_issue"], "CF-V-SCHEMA")
        self.assertIn("confidence", record["validation_fields"])
        self.assertNotIn("private string", str(record))
        self.assertFalse(remember("Learner 1", record))

    def test_uncertainty_is_not_a_validation_error(self):
        record = attempt(confidence="low")
        self.assertEqual(record["review_reason"], "insufficient_evidence")
        self.assertFalse(record["validation_issue"])
