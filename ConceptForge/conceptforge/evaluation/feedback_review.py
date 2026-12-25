"""Week 6.4 offline review of feedback from the frozen Week 6.3 report."""
import argparse
import csv
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from evaluation import assessment_dataset as ds
from evaluation import heldout
from evaluation.assessment_dataset import require

PROTOCOL = "6.4-feedback-1"
DIMENSIONS = ("accuracy", "relevance", "actionability")
EMPTY = dict(accuracy=None, relevance=None, actionability=None, recognised=False, note="")
DB = "feedback.sqlite3"


def source_path():
    return heldout.directory() / "test_report" / "analysis.json"


def directory():
    return heldout.directory().parents[1] / "Week 6.4" / "Feedback"


def verify_report(data):
    rows, _, digest = ds.load()
    m = data["metadata"]
    require(data["study"] == "Held-out" and m["protocol"] == heldout.PROTOCOL
            and m["plan"] == heldout.PLAN_HASH and m["dataset"] == digest == heldout.pilot.DATASET
            and m["validator"] == heldout.pilot.engine.VERSION and m["model"] == heldout.MODEL,
            "Expected the original Week 6.3 held-out report and matching project files.")
    jobs = heldout.test_plan(rows)
    cases = {r["id"]: r for r in ds.inputs(rows, "test")}
    require(set(m["labels"]) == set(cases), "Incomplete reference labels.")
    for cid, row in cases.items():
        ds.validate_label(row, m["labels"][cid])
    events = []
    for reply in data["attempts"]:
        if reply["status"] == "request_error":
            events.append(reply)
        else:
            event = {k: v for k, v in reply.items()
                     if k not in ("raw", "validated", "expected", "issue", "review")}
            events.append(dict(event, status="returned"))
    require(ds.fingerprint(events) == m["checksum"], "Source log checksum mismatch.")
    replay, count = heldout.replay(events, jobs, m["labels"])
    require(count == 120 and replay == data["attempts"], "Incomplete or inconsistent Week 6.3 report.")
    return cases, [e for e in replay if e["status"] != "request_error"]


def plan(cases, replies, checksum):
    cards, links = {}, []
    for reply in replies:
        cid = reply["case"]
        row = cases[cid]
        for stage in ("raw", "validated"):
            result = reply[stage]
            token = None
            if result is not None:
                feedback = result["feedback"]
                require(isinstance(feedback, str) and feedback.strip(), "Empty feedback.")
                token = ds.fingerprint([PROTOCOL, cid, feedback])
                cards[token] = dict(case=cid, question=row["question_id"], answer=row["answer"],
                                    feedback=feedback)
            links.append(dict(case=cid, arm=reply["arm"], stage=stage, token=token,
                              issue=reply["issue"] if stage == "validated" else ""))
    require(cards, "No reviewable feedback.")
    for seed in range(500):
        order = sorted(cards, key=lambda t: ds.fingerprint([checksum, seed, t]))
        if all(cards[a]["case"] != cards[b]["case"] for a, b in zip(order, order[1:])):
            break
    numbers = {t: i for i, t in enumerate(order, 1)}
    for link in links:
        link["number"] = numbers.get(link.pop("token"))
    items = {str(i): cards[t] for t, i in numbers.items()}
    content = dict(protocol=PROTOCOL, source=checksum, items=items, links=links)
    return dict(content, signature=ds.fingerprint(content))


def load(path=None):
    path = path or source_path()
    require(path.is_file(), f"Missing {path}. Run python -m evaluation.heldout --report first.")
    data = ds.read_json(path)
    cases, replies = verify_report(data)
    return plan(cases, replies, data["metadata"]["checksum"])


def validate(mark):
    require(isinstance(mark, dict) and mark.keys() == EMPTY.keys(), "Unexpected rating fields.")
    for key in DIMENSIONS:
        v = mark[key]
        require(v is None or (type(v) is int and v in (0, 1, 2)) or
                (key == "accuracy" and v == "NA"), "Invalid rubric score.")
    require(type(mark["recognised"]) is bool and isinstance(mark["note"], str)
            and len(mark["note"]) <= 500, "Invalid note or recognition flag.")


def complete(mark):
    return all(mark.get(k) is not None for k in DIMENSIONS)


def pending(study, state):
    return [i for i in study["items"] if not complete(state["marks"].get(i, {}))]


def initial(study):
    return dict(signature=study["signature"], revision=0, marks={}, locked=None)


def decode(row, study):
    if row is None:
        return initial(study)
    state = json.loads(row[0])
    require(ds.fingerprint(state) == row[1], "Saved review failed its integrity check.")
    require(state["signature"] == study["signature"],
            "Review belongs to different evidence or a different protocol. Restore the original report.")
    for i, mark in state["marks"].items():
        require(i in study["items"], "Unknown review item.")
        validate(mark)
    require(not state["locked"] or not pending(study, state), "Incomplete locked review.")
    return state


def read(folder, study):
    path = folder / DB
    if not path.exists():
        return initial(study)
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return decode(db.execute("SELECT payload, digest FROM review WHERE id=1").fetchone(), study)


def update(folder, study, previous, number=None, mark=None, *, lock=False):
    require(not previous["locked"], "The ratings are locked.")
    if lock:
        require(number is None and mark is None and not pending(study, previous),
                "Finish all three ratings for every item before locking.")
    else:
        require(number in study["items"], "Unknown review item.")
        validate(mark)
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS review (id INTEGER PRIMARY KEY, payload TEXT, digest TEXT)")
        db.execute("BEGIN IMMEDIATE")
        current = decode(db.execute("SELECT payload, digest FROM review WHERE id=1").fetchone(), study)
        require(current == previous, "Review changed in another window. Refresh before continuing.")
        current["revision"] += 1
        if lock:
            current["locked"] = datetime.now(timezone.utc).isoformat()
        else:
            current["marks"][number] = dict(mark)
        db.execute("INSERT OR REPLACE INTO review VALUES (1, ?, ?)",
                   (json.dumps(current), ds.fingerprint(current)))
        return current


def results(study, state):
    require(state["locked"] and state["signature"] == study["signature"] and not pending(study, state),
            "Complete and lock the review in Streamlit before revealing results.")
    rows = []
    for ref in study["links"]:
        n = ref["number"]
        mark = state["marks"][str(n)] if n else {}
        rows.append(dict(ref, **mark))
    summary = []
    for stage in ("raw", "validated"):
        for arm in "ABC":
            group = [r for r in rows if r["stage"] == stage and r["arm"] == arm]
            rated = [r for r in group if r["number"]]
            for key in DIMENSIONS:
                values = [r[key] for r in rated]
                eligible = len(values) - values.count("NA")
                summary.append(dict(stage=stage, arm=arm, criterion=key, total=len(group),
                                    unavailable=len(group)-len(rated), recognised=sum(r["recognised"] for r in rated),
                                    no_claim=values.count("NA"), scored=eligible, zero=values.count(0),
                                    one=values.count(1), two=values.count(2),
                                    top_percent=round(100*values.count(2)/eligible, 1) if eligible else None))
    return rows, summary


def export(folder, study, state):
    rows, summary = results(study, state)
    ds.write_json(folder / "feedback_results.json",
                  dict(protocol=PROTOCOL, source=study["source"], review=state, rows=rows, summary=summary))
    with (folder / "feedback_summary.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="Export locked ratings only")
    args = parser.parse_args()
    try:
        study = load()
        folder = directory()
        state = read(folder, study)
        total = len(study["items"])
        done = total - len(pending(study, state))
        print(f"Week 6.4 | 120 replies verified | {total} distinct review items | {done}/{total} complete")
        print("Offline | No model calls or learner profile changes.")
        if args.report:
            for row in export(folder, study, state):
                print(row["stage"], row["arm"], row["criterion"],
                      f"top score {row['two']}/{row['scored']} | N/A {row['no_claim']} | unavailable {row['unavailable']}")
            print("Report saved in", folder)
        else:
            print("Locked. Use --report to export." if state["locked"] else
                  "Open with python -m streamlit run evaluation/review_feedback.py --server.address localhost --server.port 8503")
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f"Cannot continue with this review. {exc}") from exc


if __name__ == "__main__":
    main()
