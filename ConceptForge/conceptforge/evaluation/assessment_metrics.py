"""Descriptive paired comparisons. Only complete, validated study logs are reported."""
import csv
import itertools
from collections import Counter
from pathlib import Path
from statistics import median

from evaluation import assessment_dataset as ds
from evaluation.assessment_prompts import ARMS

STAGES = ("raw", "validated")
TAGS = ("NONE", *ds.CODES)
MISSING = "unavailable"


def fraction(numerator, denominator):
    return numerator / denominator if denominator else None


def pair(pred):
    return ds.pair(pred) if pred else (MISSING, MISSING)


def metrics(rows, stage):
    counts = Counter()
    for event in rows:
        truth = ds.pair(event["expected"])
        pred = pair(event[stage])
        counts["verdict"] += pred[0] == truth[0]
        counts["tag"] += pred[1] == truth[1]
        counts["joint"] += pred == truth
        counts["uncertain"] += pred[0] == "uncertain"
        if event[stage] is None:
            counts["missing_positive" if truth[1] != "NONE" else "missing_negative"] += 1
            continue
        positive = pred[1] != "NONE"
        actual = truth[1] != "NONE"
        counts["tp" if positive and actual else "fp" if positive else "fn" if actual else "tn"] += 1
    n = len(rows)
    tp, fp, tn, fn = (counts[k] for k in ("tp", "fp", "tn", "fn"))
    return dict(n=n, usable=tp+fp+tn+fn, unavailable=n-tp-fp-tn-fn,
                missing_positive=counts["missing_positive"], missing_negative=counts["missing_negative"],
                verdict_matches=counts["verdict"], verdict_accuracy=fraction(counts["verdict"], n),
                tag_matches=counts["tag"], tag_accuracy=fraction(counts["tag"], n),
                joint_matches=counts["joint"], joint_accuracy=fraction(counts["joint"], n),
                uncertain=counts["uncertain"], uncertain_rate=fraction(counts["uncertain"], n),
                tp=tp, fp=fp, tn=tn, fn=fn, precision=fraction(tp, tp+fp), recall=fraction(tp, tp+fn),
                f1=fraction(2*tp, 2*tp+fp+fn), false_positive_rate=fraction(fp, fp+tn),
                false_negative_rate=fraction(fn, fn+tp))


def matrix(rows, stage, field, categories):
    counts = Counter((ds.pair(e["expected"])[field], pair(e[stage])[field]) for e in rows)
    return [[counts[y, p] for p in (*categories, MISSING)] for y in categories]


def paired(rows, stage):
    matches = {(e["case"], e["arm"]): ds.pair(e["expected"]) == pair(e[stage]) for e in rows}
    cases = sorted({e["case"] for e in rows})
    for left, right in itertools.combinations(ARMS, 2):
        c = Counter((matches[cid, left], matches[cid, right]) for cid in cases)
        yield dict(stage=stage, left=left, right=right, n=len(cases), both=c[True, True],
                   left_only=c[True, False], right_only=c[False, True], neither=c[False, False],
                   right_minus_left=(c[False, True]-c[True, False])/len(cases))


def tables(events, labels):
    done = [e for e in events if e["status"] != "request_error"]
    ids = Counter((e["case"], e["arm"]) for e in done)
    ds.require(labels and ids == Counter(itertools.product(labels, ARMS)), "Incomplete or repeated case comparison")
    ds.require(all(e["expected"] == labels[e["case"]] for e in done), "Unexpected labels")
    out = {k: [] for k in ("scores", "resources", "paired", "concepts", "confusion", "decisions")}
    for stage in STAGES:
        out["paired"].extend(paired(done, stage))
    for arm in ARMS:
        rows = [e for e in done if e["arm"] == arm]
        invalid = sum(e["status"] == "invalid" for e in rows)
        errors = sum(e["status"] == "request_error" and e["arm"] == arm for e in events)
        tokens = [e["total_tokens"] for e in rows if e.get("total_tokens") is not None]
        out["resources"].append(dict(arm=arm, completed=len(rows), request_errors=errors,
            request_error_rate=errors/(len(rows)+errors), invalid=invalid, invalid_rate=invalid/len(rows),
            token_reports=len(tokens), tokens=sum(tokens) if tokens else None,
            mean_tokens=fraction(sum(tokens), len(tokens)), median_seconds=median(e["seconds"] for e in rows)))
        for stage in STAGES:
            out["scores"].append(dict(arm=arm, stage=stage, **metrics(rows, stage)))
            for code in ds.CODES:
                group = [e for e in rows if e["question_id"][:3] == code]
                out["concepts"].append(dict(arm=arm, stage=stage, concept=code, **metrics(group, stage)))
            for field, categories in enumerate((ds.VERDICTS, TAGS)):
                grid = matrix(rows, stage, field, categories)
                for truth, line in zip(categories, grid):
                    for prediction, count in zip((*categories, MISSING), line):
                        out["confusion"].append(dict(arm=arm, stage=stage, target=("verdict","tag")[field],
                            expected=truth, predicted=prediction, count=count))
        for e in rows:
            expected, raw, final = ds.pair(e["expected"]), pair(e["raw"]), pair(e["validated"])
            out["decisions"].append(dict(case=e["case"], question=e["question_id"], arm=arm,
                expected_verdict=expected[0], expected_tag=expected[1], raw_verdict=raw[0], raw_tag=raw[1],
                final_verdict=final[0], final_tag=final[1], raw_match=raw==expected,
                validated_match=final==expected, status=e["status"], issue=e["issue"], review=e["review"],
                feedback_changed=bool(e["validated"] and e["raw"]["feedback"] != e["validated"]["feedback"])))
    return out


def export(folder, title, events, labels, metadata):
    from evaluation.assessment_figures import draw
    out = tables(events, labels)
    if "first" in metadata:
        first = metadata["first"]
        ds.require(set(first) == set(labels), "Missing first-pass cases.")
        initial = [{**e, "expected": first[e["case"]]} for e in events]
        out["first_pass_scores"] = tables(initial, first)["scores"]
        metadata = dict(metadata, changed_labels=sum(first[c] != labels[c] for c in labels))
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in out.items():
        with (folder / (name + ".csv")).open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    ds.write_json(folder / "analysis.json", dict(study=title, metadata=metadata,
                  tables=out, attempts=events))
    draw(folder, title, out, events)
    return out
