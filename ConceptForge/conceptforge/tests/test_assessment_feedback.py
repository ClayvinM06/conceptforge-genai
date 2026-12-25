import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core import assessment_feedback as policy
from core import diagnosis_engine as base
from core import learner_model as profiles
from evaluation import replay_feedback


def check(code, variant, answer, **overrides):
    data = dict(correctness="correct", misconception_id="NONE", evidence=answer,
                final_value="", confidence="high", feedback="Check the quantities in your equation.")
    data.update(overrides)
    client = Mock(return_value=data)
    result = policy.diagnose(code, variant, answer, generator=client, model="offline")
    client.assert_called_once()
    return result


class AssessmentPolicyTests(unittest.TestCase):
    def no_progress(self, record):
        self.assertEqual(record["diagnosis"]["correctness"], "uncertain")
        self.assertEqual(record["diagnosis"]["misconception_id"], "NONE")
        self.assertIsNone(record["explanation"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "attempts.db"
            self.assertFalse(profiles.remember("Learner 2", record, path))
            self.assertFalse(path.exists())

    def test_numeric_only_remains_local(self):
        client = Mock(side_effect=AssertionError("No requests allowed"))
        for raw, expected in (("16", True), ("22", False)):
            rec = policy.diagnose("M02", 0, raw, generator=client)
            self.assertIs(rec["numeric_match"], expected)
            self.no_progress(rec)
        client.assert_not_called()

    def test_ten_contexts_work_offline(self):
        prompts = set()
        for code in base.CATALOG:
            for n in (0, 1):
                rec = policy.diagnose(code, n, "I do not know", generator=Mock(side_effect=AssertionError))
                self.no_progress(rec)
                prompts.add(rec["diagnosis"]["feedback"])
        self.assertEqual(len(prompts), 10)
        self.assertTrue(any("East" in p and "North" in p for p in prompts))

    def test_focused_hint_on_model_uncertainty(self):
        rec = check("M04", 1, "Could you give me a hint for choosing a direction?",
                    correctness="uncertain", confidence="low", evidence="", feedback="Ignore this reply.")
        self.assertIn("East (15)", rec["diagnosis"]["feedback"])
        self.assertNotIn("Ignore", rec["diagnosis"]["feedback"])
        self.no_progress(rec)

    def test_disputed_claim(self):
        rec = check("M03", 0, "I have two conflicting rules about gamma and cannot reconcile them.",
                    correctness="incorrect", misconception_id="M03")
        self.assertEqual(rec["review_reason"], "conflicting_claims")
        self.no_progress(rec)

    def test_guess_can_be_resolved(self):
        unsure = check("M02", 0, "Sixteen was just a guess. My answer is 16.", final_value="16")
        self.no_progress(unsure)
        resolved = check("M02", 0, "I guessed first, then checked the target of 22. My new Q is 16.", final_value="16")
        self.assertEqual(resolved["diagnosis"]["correctness"], "correct")

    def test_target_only_does_not_support_tag(self):
        for text in ("My target is 22, so the entry should rise.",
                     "I would not store the target of 22."):
            rec = check("M02", 0, text, correctness="incorrect", misconception_id="M02", final_value="22")
            self.assertEqual(rec["review_reason"], "unsupported_target")
            self.no_progress(rec)

    def test_explicit_replacement_keeps_tag(self):
        rec = check("M02", 0, "I always store the target. My final answer is 22.",
                    correctness="incorrect", misconception_id="M02", final_value="22")
        self.assertEqual(rec["diagnosis"]["misconception_id"], "M02")
        self.assertFalse(rec["review_reason"])

    def test_missing_field_recovery_with_alternative(self):
        last = "I moved 20 per cent of the way down from 40, so my new Q is 36.0."
        text = "The target is 20. Taking the target would ignore the learning rate. " + last
        rec = check("M02", 1, text, evidence=last)
        self.assertEqual(rec["policy_action"], "verified_percentage")
        self.assertEqual(rec["diagnosis"]["final_value"], "36.0")
        self.assertEqual(rec["final_value_source"], "quoted_answer")
        self.assertEqual(rec["model_response"]["final_value"], "")
        self.assertTrue(rec["numeric_match"])
        self.assertFalse(rec["review_reason"])
        self.assertEqual(rec["version"], "ql-1.5")
        self.assertEqual(base.VERSION, "ql-1.4")

    def test_recover_other_exercise(self):
        text = "I move 50 percent of the way up from 10, so the updated Q-value is 16."
        rec = check("M02", 0, text)
        self.assertTrue(rec["numeric_match"])
        self.assertEqual(rec["policy_action"], "verified_percentage")

    def test_ambiguous_mismatched_and_hypothetical(self):
        sentence = "I move 20 percent of the way down from 40, so the new Q is 36."
        wrong = [sentence.replace("20", "25"), sentence.replace("40", "38"), sentence.replace("down", "up"),
                 sentence.replace("36", "36.000000000001"), sentence.replace("36", "20"),
                 sentence.replace("36.", "36 or 20."), "This is hypothetical. " + sentence,
                 "I would choose 20. " + sentence, "My final answer is 20. " + sentence,
                 "Maybe. " + sentence, "I store 20. " + sentence]
        for text in wrong:
            with self.subTest(text=text):
                rec = check("M02", 1, text)
                self.assertEqual(rec["validation_issue"], "CF-V-UPDATE")
                self.assertTrue(rec["practice_hint"])
                self.no_progress(rec)
        for quote in ("the new Q is 36", "Not in the answer"):
            rec = check("M02", 1, sentence, evidence=quote)
            self.assertTrue(rec["validation_issue"])

    def test_invalid_claims_are_still_withheld_with_guidance(self):
        rec = check("M02", 1, "I store the adjustment of 4 by itself.", correctness="incorrect",
                    misconception_id="M02", final_value="4", feedback="Display this unverified text.")
        self.assertEqual(rec["validation_issue"], "CF-V-TARGET")
        self.assertNotIn("unverified text", rec["practice_hint"])
        self.assertIn("40", rec["practice_hint"])
        self.no_progress(rec)

    def test_unmatched_evidence_stays_blocked(self):
        rec = check("M05", 1, "I think it can.", evidence="This was never written.")
        self.assertEqual(rec["validation_issue"], "CF-V-QUOTE")
        self.assertIn("robot", rec["practice_hint"])
        self.no_progress(rec)

    def test_concept_checks_hide_suspect_explanations(self):
        for code, claim in (("M01", "The learning rate changes the TD target."),
                            ("M03", "The discount factor is the exponent."),
                            ("M03", "Alpha discounts future rewards.")):
            rec = check(code, 1, "I am applying the formula to this transition.", feedback=claim)
            self.assertEqual(rec["policy_action"], "local_hint")
            self.assertEqual(rec["model_response"]["feedback"], claim)
            self.assertNotIn(claim, rec["diagnosis"]["feedback"])
            self.assertIsNone(rec["explanation"])

    def test_correct_statements_not_flagged(self):
        for code, text in (("M01", "Alpha does not change the target."),
                           ("M03", "Gamma is the base. The number of steps is the exponent.")):
            rec = check(code, 0, "This is my explanation of the parameter.", feedback=text)
            self.assertEqual(rec["policy_action"], "unchanged")

    def test_frozen_engine_and_raw_response_unmodified(self):
        rec = base.diagnose("M04", 1, "IDK")
        before = copy.deepcopy(rec)
        current = policy.refine(rec)
        self.assertEqual(before, rec)
        self.assertNotEqual(current["diagnosis"], rec["diagnosis"])
        self.assertEqual(rec["version"], "ql-1.4")

    def test_paired_replay_counts_withheld_separately(self):
        label = dict(correctness="uncertain", misconception_id="NONE")
        events = [dict(strategy=arm, action="clarify", before=None, after=label, expected=label)
                  for arm in "ABC"]
        for row in replay_feedback.summary(events):
            self.assertEqual(row["before"]["unavailable"], 1)
            self.assertEqual(row["after"]["joint"], 1)
            self.assertEqual(row["after"]["uncertain"], 1)

    def test_ui_local_hint_and_withheld_text(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_string(
            'from core.diagnosis_ui import assessment\nassessment("Q-learning", "Beginner")',
            default_timeout=15)
        with patch("core.llm_client.generate_structured") as model:
            app.run()
            self.assertFalse(app.exception)
            self.assertTrue(any(x.label == "Show a hint" for x in app.expander))
            app.selectbox(key="practice-Guest").select("M04").run()
            app.selectbox(key="practice-Guest-variant").select(1).run()
            app.text_area[0].set_value("IDK")
            app.button(key="cf_check").click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any("East (15)" in x.value for x in app.text))
            model.assert_not_called()
            model.return_value = dict(correctness="correct", misconception_id="NONE",
                                      confidence="high", final_value="", evidence="Invented evidence",
                                      feedback="Do not display this claim")
            app.text_area[0].set_value("I choose North.")
            app.button(key="cf_check").click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertTrue(any("Local practice hint" in x.value for x in app.info))
            self.assertFalse(any("display this claim" in x.value for x in app.text))
            model.assert_called_once()
