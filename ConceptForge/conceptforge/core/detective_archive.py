import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def directory():
    return Path.home() / "Documents" / "ConceptForge Evidence" / "Week 5.1" / "Mistake Detective"


def save_attempt(record, level, *, coaching=None, failure=None, reasoning=None):
    if not re.fullmatch(r"[a-f0-9]{32}", record["id"]) or not re.fullmatch(r"Q[1-6]", record["case"]):
        raise ValueError("Invalid attempt identity.")
    when = datetime.fromisoformat(record["time_utc"]).strftime("%Y%m%dT%H%M%SZ")
    folder = directory()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    file = folder / f"{when}_{record['case']}_{record['id']}.json"
    if file.is_symlink():
        raise ValueError("Unexpected file link.")
    if file.exists():
        saved = json.loads(file.read_text(encoding="utf-8"))
        if not isinstance(saved, dict) or saved.get("id") != record["id"] or saved.get("case") != record["case"]:
            raise ValueError("Conflicting record.")
    else:
        saved = {"coaching": None, "events": []}
    saved.update(record, level=level)
    event = {"saved_at_utc": datetime.now(timezone.utc).isoformat()}
    if coaching is not None:
        event.update(kind="feedback", coaching=coaching, reasoning=reasoning)
        saved["coaching"] = coaching
    elif failure:
        event.update(kind="feedback_error", code=failure, reasoning=reasoning)
    else:
        event.update(kind="reveal" if record["solution_requested"] else "check")
    if not isinstance(saved.get("events"), list):
        raise ValueError("Unrecognised record.")
    saved["events"].append(event)
    saved["last_event"] = event["kind"]
    payload = json.dumps(saved, ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_text(payload, encoding="utf-8")
        os.replace(temp, file)
    finally:
        temp.unlink(missing_ok=True)
    return file
