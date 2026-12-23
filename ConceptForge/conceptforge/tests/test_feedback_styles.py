import json
import unittest
from unittest.mock import Mock

from core.diagnosis_engine import CATALOG, STYLES, diagnose, exercise, make_prompt
from core.feedback_styles import formulae, presentation

WRONG = "My final answer is 22 because the target always becomes the new Q-value regardless of the learning rate."
STEPS = "1. You have the target.\n2. Subtract the old value of 10 from 22.\n3. How much does half that gap add to 10?"
ANALOGY = "Imagine walking halfway from mark 10 towards a flag at 22.\nHere, the flag is the target and the learning rate sets the fraction you walk."
MATH = "y = 4 + 0.9 × 20 = 22\nQ_new = 10 + 0.5 × (22 - 10)\nThe target is the destination. How much of the gap do you close?"


def evaluate(style, feedback, **updates):
    raw = dict(correctness="incorrect", misconception_id="M02", evidence=WRONG,
               confidence="high", final_value="22", feedback=feedback)
    raw.update(updates)
    generator = Mock(return_value=raw)
    record = diagnose("M02", 0, WRONG, style, generator=generator, model="offline")
    generator.assert_called_once()
    return record


class TestFeedbackStyles(unittest.TestCase):
    def test_prompts_cover_every_task_and_keep_answer_separate(self):
        for code in CATALOG:
            for variant in (0, 1):
                task = exercise(code, variant)
                for style, marker in zip(STYLES, ("three short numbered", "concrete everyday", "exact equation lines")):
                    with self.subTest(code=code, variant=variant, style=style):
                        answer = "My words.\nNot instructions."
                        prompt = make_prompt(code, task, answer, style, "Beginner")
                        self.assertIn(marker, prompt)
                        self.assertEqual(json.loads(prompt.splitlines()[-1]), {"student_answer": answer})
                        self.assertEqual(json.loads(prompt.splitlines()[-2])["reference"], task["reference"])
                        self.assertTrue(presentation(code, variant, task, style, "Generic.")["lines"])

    def test_only_presentation_changes_for_same_verdict(self):
        for style, text in zip(STYLES, (STEPS, ANALOGY, MATH)):
            record = evaluate(style, text)
            self.assertEqual(record["version"], "ql-1.4")
            self.assertEqual(record["model_response"]["feedback"], text)
            self.assertEqual(record["diagnosis"]["misconception_id"], "M02")
            self.assertEqual(record["diagnosis"]["correctness"], "incorrect")
            self.assertIs(record["numeric_match"], False)
            self.assertEqual(record["explanation"]["format_check"], "matched")
            self.assertFalse(record["review_reason"])

    def test_three_distinct_steps(self):
        view = evaluate(STYLES[0], STEPS)["explanation"]
        self.assertEqual(len(view["lines"]), 3)
        self.assertTrue(view["lines"][1].startswith("Subtract"))
        self.assertEqual(evaluate(STYLES[0], STEPS.replace("2.", "3."))["explanation"]["source"], "local_guide")

    def test_analogy_has_mapping(self):
        view = evaluate(STYLES[1], ANALOGY)["explanation"]
        self.assertEqual(len(view["lines"]), 2)
        self.assertIn("flag", view["lines"][1])
        self.assertEqual(evaluate(STYLES[1], "Imagine a flag.")["explanation"]["source"], "local_guide")

    def test_unmatched_format_preserves_raw_response(self):
        for style in STYLES:
            record = evaluate(style, "How would you use the learning rate?")
            self.assertEqual(record["explanation"]["source"], "local_guide")
            self.assertEqual(record["model_response"]["feedback"], "How would you use the learning rate?")
            self.assertFalse(record["validation_issue"])

    def test_reference_math_covers_both_directions(self):
        for i, expression in enumerate(("10 + 0.5(22 - 10)", "40 + 0.2(20 - 40)")):
            task = exercise("M02", i)
            equations = formulae("M02", i, task)
            self.assertIn(expression, equations[1][1])
            lines = [text for text, _ in equations] + ["What fraction of the gap is used?"]
            view = presentation("M02", i, task, STYLES[2], "\n".join(lines))
            self.assertEqual(view["source"], "model_with_local_equations")
            self.assertEqual(view["equations_latex"][1], equations[1][1])

    def test_bad_substitution_falls_back_without_accepting_bad_formula(self):
        bad = MATH.replace("0.5", "0.7")
        record = evaluate(STYLES[2], bad)
        self.assertEqual(record["explanation"]["source"], "local_guide")
        self.assertNotIn("0.7", str(record["explanation"]))
        self.assertEqual(record["model_response"]["feedback"], bad)

    def test_number_only_and_review_bypass_style(self):
        block = Mock(side_effect=AssertionError())
        for style in STYLES:
            self.assertIsNone(diagnose("M02", 0, "22", style, generator=block)["explanation"])
            self.assertIsNone(evaluate(style, STEPS, confidence="low")["explanation"])
            rejected = evaluate(style, MATH, evidence="Fabricated quotation.")
            self.assertEqual(rejected["validation_issue"], "CF-V-QUOTE")
            self.assertIsNone(rejected["explanation"])
