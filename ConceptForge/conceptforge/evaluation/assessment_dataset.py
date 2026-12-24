"""Week 6.1 offline assessment dataset and review records."""
import hashlib
import json
import os
import re
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from core.diagnosis_engine import CATALOG, exercise

HERE = Path(__file__).resolve().parent
SPLITS = {"pilot": 1, "test": 4}
VERDICTS = ("correct", "partially_correct", "incorrect", "uncertain")
CODES = tuple(f"M0{i}" for i in range(1, 6))


def read_json(path):
    def unique(pairs):
        obj = dict(pairs)
        if len(pairs) != len(obj):
            raise ValueError(f"Duplicate key in {path.name}")
        return obj
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def context(question_id):
    code, index = question_id.split("-")
    task = exercise(code, int(index) - 1)
    return dict(task, **{k: CATALOG[code][k] for k in ("concept", "rubric", "misconception")})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_label(row, label):
    cid = row["id"]
    require(isinstance(label, dict) and label.get("correctness") in VERDICTS, f"{cid} invalid verdict")
    tag = label.get("misconception_id")
    require(tag in ("NONE", row["question_id"][:3]), f"{cid} invalid misconception")
    require(tag == "NONE" or label["correctness"] in ("incorrect", "partially_correct"),
            f"{cid} use NONE for correct or uncertain responses")


def validate(rows, key):
    questions = {f"{code}-{n}" for code in CODES for n in (1, 2)}
    require(isinstance(rows, list) and isinstance(key, dict), "Invalid dataset format")
    counts, ids, answers = Counter(), set(), set()
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"id", "split", "question_id", "answer"}
                and all(isinstance(v, str) for v in row.values()), "Invalid input fields")
        cid, qid, split, answer = (row[k] for k in ("id", "question_id", "split", "answer"))
        require(re.fullmatch(r"W6-\d{3}", cid) and cid not in ids, f"Bad or repeated ID {cid}")
        require(qid in questions and split in SPLITS, f"{cid} invalid question or split")
        normal = " ".join(answer.casefold().split())
        require(normal and len(answer) <= 1600 and normal not in answers, f"{cid} empty, long or duplicate")
        label = key.get(cid)
        validate_label(row, label)
        require(set(label) == {"correctness", "misconception_id", "rationale"}
                and isinstance(label["rationale"], str) and label["rationale"].strip(), f"{cid} invalid key")
        ids.add(cid)
        answers.add(normal)
        counts[split, qid] += 1
    require(ids == set(key), "Key does not match the cases")
    for question in sorted(questions):
        for split, amount in SPLITS.items():
            require(counts[split, question] == amount, f"Expected {amount} {split} items for {question}")


def inputs(rows, split):
    require(split in SPLITS, "Unknown split")
    return [dict(id=r["id"], question_id=r["question_id"], answer=r["answer"])
            for r in rows if r["split"] == split]


def fingerprint(data):
    raw = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def load():
    rows = read_json(HERE / "assessment_cases.json")
    key = read_json(HERE / "assessment_draft_key.json")
    validate(rows, key)
    tasks = {r["question_id"]: context(r["question_id"]) for r in rows}
    return rows, key, fingerprint({"inputs": rows, "draft": key, "tasks": tasks})


def directory():
    return Path.home() / "Documents" / "ConceptForge Evidence" / "Week 6.1" / "Assessment"


def pair(label):
    return label["correctness"], label["misconception_id"]


def decision(row, verdict, tag, note=""):
    data = {"correctness": verdict, "misconception_id": tag, "note": note.strip()}
    validate_label(row, data)
    return data


def conflicts(items, state, key):
    first = state["first"]
    return [r for r in items if r["id"] in first and pair(first[r["id"]]) != pair(key[r["id"]])]


def validate_state(items, state, key, digest):
    lookup = {r["id"]: r for r in items}
    require(isinstance(state, dict) and state.get("dataset") == digest, "Review belongs to another dataset")
    require(state.get("split") == items[0]["split"], "Wrong split")
    for stage in ("first", "resolved"):
        part = state.get(stage)
        require(isinstance(part, dict) and part.keys() <= lookup.keys(), "Unknown review IDs")
        for cid, value in part.items():
            validate_label(lookup[cid], value)
            require(isinstance(value.get("note"), str), "Missing note field")
            if stage == "resolved":
                require(value["note"].strip(), "Explain the resolution")
    if state["resolved"]:
        require(len(state["first"]) == len(items), "First pass is incomplete")
        allowed = {r["id"] for r in conflicts(items, state, key)}
        require(state["resolved"].keys() <= allowed, "Unexpected resolution")


def read_state(folder, items, key, digest):
    split = items[0]["split"]
    path = folder / f"{split}_review.json"
    state = read_json(path) if path.exists() else dict(dataset=digest, split=split, first={}, resolved={})
    validate_state(items, state, key, digest)
    return state


def write_json(path, data, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if exclusive:
        with path.open("x", encoding="utf-8") as f:
            f.write(text)
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        temp.write_text(text, encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save(folder, items, key, state, cid, value):
    split = state["split"]
    require(not (folder / f"{split}_final.json").exists(), "Labels already finalised")
    require(read_state(folder, items, key, state["dataset"]) == state, "Review changed. Refresh first.")
    stage = "first" if len(state["first"]) < len(items) else "resolved"
    updated = {**state, stage: {**state[stage], cid: value}}
    validate_state(items, updated, key, state["dataset"])
    write_json(folder / f"{split}_review.json", updated)
    return updated


def finalise(folder, items, key, state):
    split = state["split"]
    require(read_state(folder, items, key, state["dataset"]) == state, "Review changed. Refresh first.")
    require(len(state["first"]) == len(items), "Review every response first")
    require(len(state["resolved"]) == len(conflicts(items, state, key)), "Unresolved differences")
    labels = {**state["first"], **state["resolved"]}
    record = dict(dataset=state["dataset"], split=split, labels=labels, labels_sha256=fingerprint(labels),
                  review_sha256=fingerprint(state), saved_utc=datetime.now(timezone.utc).isoformat())
    write_json(folder / f"{split}_final.json", record, exclusive=True)


def verify_final(folder, state, items, key):
    split = state["split"]
    path = folder / f"{split}_final.json"
    if not path.exists():
        return False
    data = read_json(path)
    labels = {**state["first"], **state["resolved"]}
    require(isinstance(data, dict) and data.get("dataset") == state["dataset"] and data.get("split") == split
            and len(labels) == len(items) and len(conflicts(items, state, key)) == len(state["resolved"])
            and data.get("review_sha256") == fingerprint(state) and data.get("labels") == labels
            and data.get("labels_sha256") == fingerprint(labels), "Final labels and review disagree")
    return True


def main():
    rows, key, digest = load()
    print("Week 6.1 | Offline assessment dataset")
    print(f"{len(rows)} unique responses | 10 questions | 5 concepts")
    for code in CODES:
        group = [r for r in rows if r["question_id"].startswith(code)]
        print(code, CATALOG[code]["concept"], "|", len(group), "responses")
    for split in SPLITS:
        items = [r for r in rows if r["split"] == split]
        state = read_state(directory(), items, key, digest)
        status = "finalised" if verify_final(directory(), state, items, key) else "draft"
        print(f"{split.capitalize()} | {len(state['first'])}/{len(items)} reviewed | {status}")
    print("Dataset SHA-256", digest)
    print("No Gemini calls, profile updates or evidence writes.")


if __name__ == "__main__":
    main()
