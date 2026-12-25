"""Week 6.5 offline, paired replay of the archived Assessment outputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
from pydantic import ValidationError

from core import assessment_feedback as policy
from evaluation import feedback_review as review
from evaluation import assessment_dataset as ds
from models.diagnosis_schemas import Diagnosis


def replay(report):
    cases, replies = review.verify_report(report)
    details = []
    for event in replies:
        case = cases[event["case"]]
        code, q = case["question_id"].split("-")
        task = ds.context(case["question_id"])
        try:
            raw = Diagnosis.model_validate_json(event["text"]).model_dump(mode="json")
        except ValidationError:
            raw = None
        if raw is None:
            checked, issue, fields, reason = policy.base._validate_response({}, code, task, case["answer"])
        else:
            checked, issue, fields, reason = policy.base._validate_response(raw, code, task, case["answer"])
        ds.require(issue == event["issue"], "Original validation status changed.")
        record = dict(question_id=case["question_id"], task=task, answer=case["answer"],
                      diagnosis=checked.model_dump(), validation_issue=issue, validation_fields=fields,
                      review_reason=reason or ("insufficient_evidence" if checked.correctness == "uncertain" else ""),
                      version=policy.base.VERSION, style=policy.base.STYLES[0], numeric_match=None,
                      model_response=raw)
        updated = policy.refine(record)
        previous = event["validated"]
        current = None if updated["validation_issue"] else updated["diagnosis"]
        details.append(dict(case=event["case"], strategy=event["arm"], action=updated["policy_action"],
                            reason=updated.get("feedback_check") or updated["validation_issue"] or updated["review_reason"],
                            before=previous, after=current, practice_hint=updated.get("practice_hint"),
                            expected=event["expected"]))
    return details


def matches(row, stage):
    return row[stage] is not None and ds.pair(row[stage]) == ds.pair(row["expected"])


def summary(details):
    result = []
    for arm in "ABC":
        group = [r for r in details if r["strategy"] == arm]
        row = dict(strategy=arm, total=len(group))
        for stage in ("before", "after"):
            row[stage] = dict(joint=sum(matches(r, stage) for r in group),
                              unavailable=sum(r[stage] is None for r in group),
                              uncertain=sum(bool(r[stage]) and r[stage]["correctness"] == "uncertain" for r in group))
        row["actions"] = dict(Counter(r["action"] for r in group))
        result.append(row)
    return result


def report(path):
    source = ds.read_json(path)
    details = replay(source)
    return dict(protocol="6.5-offline-1", source=source["metadata"]["checksum"],
                baseline=policy.base.VERSION, revision=policy.VERSION, summary=summary(details), details=details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", action="store_true", help="Save a separate local JSON replay")
    parser.add_argument("--input", type=Path, default=review.source_path())
    args = parser.parse_args()
    try:
        data = report(args.input)
        print("Week 6.5 | 120 saved replies | offline replay | no Gemini requests or profile changes")
        for group in data["summary"]:
            a, b = group["before"], group["after"]
            print(group["strategy"], f"joint matches {a['joint']}/40 -> {b['joint']}/40",
                  f"| withheld {a['unavailable']} -> {b['unavailable']}",
                  f"| uncertain {a['uncertain']} -> {b['uncertain']}")
        print("Policy actions", dict(Counter(r["action"] for r in data["details"])))
        print("The cases informed these changes. New hints have no human scores.")
        if args.export:
            path = review.directory().parents[1] / "Week 6.5" / "Assessment" / "replay.json"
            if path.exists():
                ds.require(ds.read_json(path) == data, "Different Week 6.5 replay already exists. Keep it separate.")
            else:
                ds.write_json(path, data, exclusive=True)
            print("Local replay", path)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit(f"Cannot replay saved responses. {exc}") from exc


if __name__ == "__main__":
    main()
