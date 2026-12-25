"""Week 6.5 assessment policy. The frozen experiment still uses diagnosis_engine."""
import re
from decimal import Decimal

from core import diagnosis_engine as base

VERSION = "ql-1.5"
HINTS = {
    "M01": (
        "Set α to 1 in the update. Which entry is being written, and which earlier estimates can still enter the target?",
        "Mark the visited state–action pair. Which other entries are read when you form the target with γ = 0.9?",
    ),
    "M03": (
        "Set γ to zero in reward + γ × max Q. What remains, and what fraction of the gap does α = 0.5 close?",
        "Compare γ and γ² when γ = 1. Then work out what fraction of the gap α = 0.25 closes.",
    ),
    "M04": (
        "What does the maximum of 20 estimate? Think of two runs that could have different returns.",
        "Compare East (15) with North (10). Which has the higher estimate now, and could more trials change that ranking?",
    ),
    "M05": (
        "List what you observe after one action. Which stored Q-values could you use with that sample?",
        "Separate the robot’s observed reward and next state from the possible outcomes it did not see. Which inputs does one update use?",
    ),
}
CONFLICT = re.compile(
    r"\b(?:can(?:not|'t) (?:reconcile|choose between|decide (?:between|which))|"
    r"two (?:opposite|conflicting|contradictory) (?:answers|claims|rules)|"
    r"(?:these|the) (?:claims|answers|rules) contradict (?:each other|one another))\b"
)
GUESS = re.compile(r"\b(?:pure guess|just (?:a guess|guessing|guessed)|only guessing|random guess|i guessed)\b")
WITH_REASON = re.compile(r"\b(?:recalculated|verified|checked|now know|worked out|on second thought)\b")
COMMITMENT = re.compile(
    r"\b(?:final (?:answer|value|update|result)|(?:new|updated|stored) q(?:[- ]value)?|"
    r"(?:i|we) (?:would |will )?(?:store|save|write|put)|"
    r"(?:table|entry|answer) (?:is|takes|gets|(?:should|must) (?:be|take|store))|"
    r"(?:replace|replaces|overwrite|overwrites|store|storing|always take|directly use))\b"
)
UNCERTAIN_PREFIX = re.compile(
    r"\?|\b(?:if|maybe|perhaps|might|could|would|not|never|wrong|incorrect|disagree|false|"
    r"reject|doubt|guess|unsure|either|or|hypothetical|suppose|assume|imagine|possibly|"
    r"uncertain|example|claimed|says|said|claims|pretend|tentative|probably)\b|n['’]t\b", re.I
)
MOVE = re.compile(
    rf"(?:^|[.!]\s+)I (?:move|moved) (?P<pct>\d+(?:\.\d+)?)\s*(?:%|per\s*cent) "
    rf"(?:of )?(?:the )?way (?:(?P<direction>down|up) )?from (?P<old>{base.NUMBER.pattern})"
    rf"(?: (?:toward[s]?|to) (?:the )?target)?[,]? (?:so |therefore )?(?:my |the )?\Z", re.I
)
RISK = {
    "M01": (
        (r"\b(?:alpha|α|learning rate)\b.{0,30}\bonly (?:affects?|controls?|weights?) "
         r"(?:the weight (?:given )?to )?(?:the )?(?:newest|new|immediate|latest) reward\b"
         r"(?! (?:and|plus|with))"),
        r"\b(?:alpha|α|learning rate)\b.{0,30}\b(?:affects?|changes?|sets?|determines?) "
        r"(?:only )?(?:the )?(?:newly calculated )?(?:td )?target\b(?! (?:weight|contribution|term))",
    ),
    "M03": (
        r"\b(?:γ|gamma|discount factor)\s+(?:is|acts as|becomes|serves as)\s+(?:(?:the|an) )?exponent\b",
        r"\b(?:alpha|α|learning rate) (?:discounts|weights) (?:the )?future rewards?\b",
    ),
}


def normal(text):
    return " ".join(text.lower().replace("’", "'").split())


def hint(code, variant, task, answer="", reason=""):
    if code == "M02":
        old, alpha, reward, gamma, maximum = task["values"]
        if reason == "CF-V-TARGET":
            return f"Separate the target, the adjustment and the value to store. What do you add to the original Q of {old}?"
        if reason in ("CF-V-MISSING", "unsupported_target"):
            return f"After finding the target, take {alpha} times the signed gap from {old}. What value would you store?"
        if reason in ("CF-V-UPDATE", "CF-V-CONFLICT", "CF-V-NUMBER"):
            return f"Use {old} + {alpha} × (target − {old}). State one final updated Q-value and show how you got it."
        text = (f"Find the TD target using reward {reward}, γ = {gamma} and the next-state maximum of {maximum}. "
                f"How far does α = {alpha} move the current value of {old} towards it?")
    elif code == "M01" and re.search(r"\b(?:full|whole|entire) (?:td )?target\b", normal(answer)):
        text = "Which earlier Q-values can contribute to the next-state maximum in the target?"
    else:
        text = HINTS[code][variant]
    if reason == "conflicting_claims":
        return "Choose the claim you support and explain why. " + text
    if reason == "guess":
        return "Show how you would check your guess. " + text
    return text


def recover_percent(record):
    raw = record["model_response"]
    if not raw or raw.get("final_value", "").strip() or raw.get("misconception_id") != "NONE":
        return None
    answer, task = record["answer"], record["task"]
    match = base.ENDING.search(answer)
    if not match or raw.get("correctness") != "correct" or raw.get("confidence") == "low":
        return None
    prefix = answer[:match.start()]
    move = MOVE.search(prefix)
    if not move or re.search(base.FINAL_LABEL, prefix, re.I):
        return None
    quote = base.original_quote(raw["evidence"], answer)
    sentence = answer[move.start():].lstrip(".! ").rstrip(".")
    if sentence not in quote:
        return None
    old, alpha = task["values"][:2]
    direction = move["direction"]
    if (Decimal(move["pct"]) != Decimal(str(alpha))*100 or Decimal(move["old"]) != Decimal(str(old))
            or (direction and direction.lower() != ("down" if task["target"] < old else "up"))):
        return None
    earlier = re.sub(r"(?:^|(?<=[.!])\s+)\s*(?:storing|taking|using) (?:the )?(?:target|"
                     + re.escape(f"{task['target']:g}") +
                     r") would (?:skip|ignore|bypass) (?:the )?(?:blending step|learning rate|update step)\.",
                     " ", prefix[:move.start()] + ".", flags=re.I)
    if UNCERTAIN_PREFIX.search(earlier) or re.search(r"\b(?:i|we) (?:store|write|save|choose)\b", earlier, re.I):
        return None
    checked, issue, _, _ = base._validate_response(
        dict(raw, final_value=match["number"]), "M02", task, answer)
    return None if issue or checked.correctness != "correct" else checked


def concern(code, text, feedback, tag):
    for pattern in RISK.get(code, ()):
        for found in re.finditer(pattern, feedback):
            if not re.search(r"\b(?:not|never|cannot|doesn't|can't|won't)\b", found[0]):
                return "parameter_claim"
    if (code == "M03" and tag == code and
            re.search(r"\b(?:future|future rewards?) (?:is|are) (?:weighted|discounted) by", text)
            and "alpha" in text and re.search(r"\bcorrectly .{0,55}\bno discounting\b", feedback)):
        return "unverified_praise"
    return ""


def refine(original):
    code, question = original["question_id"].split("-")
    variant = int(question) - 1
    task, answer = original["task"], original["answer"]
    text = normal(answer)
    rec = dict(original, version=VERSION, baseline_version=original["version"], policy_action="unchanged")
    issue = rec["validation_issue"]
    if code == "M02" and issue == "CF-V-UPDATE":
        checked = recover_percent(rec)
        if checked:
            rec.update(diagnosis=checked.model_dump(), validation_issue="", validation_fields=[],
                       review_reason="", numeric_match=True, final_value_source="quoted_answer",
                       policy_action="verified_percentage", recommended_activity="Try the other question and explain your method.",
                       explanation=base.presentation(code, variant, task, rec["style"], checked.feedback))
            issue = ""
    if issue:
        return dict(rec, practice_hint=hint(code, variant, task, answer, issue), policy_action="withheld_with_hint")
    result = rec["diagnosis"]
    tag = result["misconception_id"]
    reason = ""
    if CONFLICT.search(text) and not WITH_REASON.search(text):
        reason = "conflicting_claims"
    elif GUESS.search(text) and not WITH_REASON.search(text):
        reason = "guess"
    elif result["correctness"] == "uncertain":
        if rec["numeric_match"] is not None:
            return rec
        reason = rec["review_reason"] or "insufficient_evidence"
    elif code == "M02" and tag == "M02" and (
        not COMMITMENT.search(text) or
        re.search(r"\b(?:never|not|don't|wouldn't|shouldn't) (?:just )?(?:store|take|use) (?:the )?(?:td )?target\b", text)
    ):
        reason = "unsupported_target"
    if reason:
        message = hint(code, variant, task, answer, reason)
        return dict(rec, diagnosis=base.clarify(message).model_dump(), explanation=None, review_reason=reason,
                    final_value_source=None, numeric_match=None, policy_action="clarify",
                    recommended_activity="Explain your reasoning before moving on.")
    risk = concern(code, text, normal(result["feedback"]), tag)
    if risk:
        message = hint(code, variant, task, answer)
        return dict(rec, diagnosis=dict(result, feedback=message), explanation=None,
                    policy_action="local_hint", feedback_check=risk)
    return rec


def diagnose(*args, **kwargs):
    return refine(base.diagnose(*args, **kwargs))
