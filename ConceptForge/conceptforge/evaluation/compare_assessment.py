"""Week 6.2 pilot. Use --run explicitly to send synthetic answers to Gemini."""
import argparse
import json
import sqlite3
import time
from contextlib import contextmanager, closing
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from pydantic import ValidationError

from core import diagnosis_engine as engine
from core.diagnosis_errors import describe_failure
from evaluation import assessment_dataset as ds
from evaluation.assessment_prompts import ARMS, plan
from models.diagnosis_schemas import Diagnosis

DATASET = "b7b7ce2e00c1e41f900acbf0d75cb17ebd4d7194fea7d0229406573d598bd167"
SETTINGS = dict(temperature=0.2, timeout_ms=90000, attempts=1, output="application/json")
PROTOCOL = "6.2-pilot-1"


def prepare():
    rows, key, digest = ds.load()
    ds.require(digest == DATASET, "Dataset changed. Verify the Week 6.1 source before continuing.")
    items = [r for r in rows if r["split"] == "pilot"]
    folder = ds.directory()
    state = ds.read_state(folder, items, key, digest)
    ds.require(ds.verify_final(folder, state, items, key),
               "Finalise the pilot in the Week 6.1 review screen first.")
    labels = {cid: dict(zip(("correctness", "misconception_id"), ds.pair(label)))
              for cid, label in {**state["first"], **state["resolved"]}.items()}
    jobs = plan(rows)
    signature = ds.fingerprint(dict(protocol=PROTOCOL, dataset=digest, jobs=jobs, labels=labels,
                                    settings=SETTINGS, schema=Diagnosis.model_json_schema(),
                                    validator=engine.VERSION))
    return jobs, labels, signature


def directory():
    return ds.directory().parents[1] / "Week 6.2" / "Assessment" / "pilot_01"


def now():
    return datetime.now(timezone.utc).isoformat()


def evaluate(job, text):
    code, index = job["question_id"].split("-")
    task = engine.exercise(code, int(index)-1)
    answer = json.loads(job["prompt"].splitlines()[-1])["student_answer"]
    try:
        raw = Diagnosis.model_validate_json(text).model_dump(mode="json")
    except ValidationError:
        return dict(status="invalid", raw=None, validated=None, issue="CF-V-SCHEMA", review="")
    final, issue, _, reason = engine._validate_response(raw, code, task, answer)
    if issue:
        return dict(status="invalid", raw=raw, validated=None, issue=issue, review="withheld")
    if final.correctness == "uncertain" and not reason:
        reason = "model_uncertain" if raw["correctness"] == "uncertain" else "low_confidence"
    return dict(status="ok", raw=raw, validated=final.model_dump(mode="json"), issue="", review=reason)


def score(attempts, labels):
    report = {}
    for arm in ARMS:
        events = [a for a in attempts if a["arm"] == arm]
        done = [a for a in events if a["status"] != "request_error"]
        counters = dict(completed=len(done), request_errors=len(events)-len(done),
                        invalid=sum(a["status"] == "invalid" for a in done))
        for field in ("raw", "validated"):
            usable = [a for a in done if a[field] is not None]
            matches = [(ds.pair(a[field]), ds.pair(labels[a["case"]])) for a in usable]
            counters[field] = dict(
                usable=len(usable),
                verdict=sum(p[0] == y[0] for p, y in matches),
                tag=sum(p[1] == y[1] for p, y in matches),
                joint=sum(p == y for p, y in matches),
                uncertain=sum(p[0] == "uncertain" for p, y in matches),
                false_positives=sum(p[1] != "NONE" and y[1] == "NONE" for p, y in matches),
                false_negatives=sum(p[1] == "NONE" and y[1] != "NONE" for p, y in matches),
            )
        report[arm] = counters
    return report


def show(attempts, labels):
    print("Pilot counts | denominators include invalid replies, exclude request errors")
    for arm, result in score(attempts, labels).items():
        n = result["completed"]
        final = result["validated"]
        print(f"{arm} {ARMS[arm]} | raw joint {result['raw']['joint']}/{n} | "
              f"validated joint {final['joint']}/{n} | invalid {result['invalid']} | "
              f"request errors {result['request_errors']}" if n else
              f"{arm} {ARMS[arm]} | no replies | request errors {result['request_errors']}")
    versions = {a.get("model_version") for a in attempts if a.get("model_version")}
    if len(versions) > 1:
        print("Warning: multiple served model versions recorded. Check before comparing arms.")


def progress(folder, jobs, signature):
    path = folder / "pilot.json"
    if not path.exists():
        return None, 0
    data = ds.read_json(path)
    ds.require(data["signature"] == signature and data["protocol"] == PROTOCOL,
               "Conditions or labels changed. Preserve the existing pilot and check the project version.")
    i = 0
    for event in data["attempts"]:
        ds.require(i < len(jobs) and all(event[k] == v for k, v in jobs[i].items()),
                   "Unexpected case, prompt or order in the saved pilot.")
        ds.require(event["status"] in ("request_error", "ok", "invalid"), "Unknown saved status")
        if event["status"] != "request_error":
            i += 1
    return data, i


@contextmanager
def writer(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "run.lock.sqlite3", timeout=0)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        yield


@contextmanager
def gemini(model):
    from core import llm_client
    from google import genai
    from google.genai import types
    opts = types.HttpOptions(timeout=SETTINGS["timeout_ms"],
                             retry_options=types.HttpRetryOptions(attempts=SETTINGS["attempts"]))
    config = types.GenerateContentConfig(response_mime_type=SETTINGS["output"],
                                         response_schema=Diagnosis, temperature=SETTINGS["temperature"])
    client = genai.Client(api_key=llm_client._api_key(), http_options=opts)
    try:
        def send(prompt):
            response = client.models.generate_content(model=model, contents=prompt, config=config)
            usage = getattr(response, "usage_metadata", None)
            return dict(text=response.text or "", model_version=getattr(response, "model_version", None),
                        total_tokens=getattr(usage, "total_token_count", None))
        yield send
    finally:
        client.close()


def run(folder, prepared, model, sdk, limit=30, pause=5, client=gemini):
    jobs, labels, signature = prepared
    with writer(folder):
        record, start = progress(folder, jobs, signature)
        if record is None:
            record = dict(signature=signature, protocol=PROTOCOL, dataset=DATASET, model=model, sdk=sdk,
                          settings=SETTINGS, validator=engine.VERSION, labels=labels, attempts=[])
        ds.require(record["model"] == model and record["sdk"] == sdk,
                   "Configured model or SDK changed. Restore the original configuration before resuming.")
        attempts = record["attempts"]
        if start == len(jobs):
            print("Pilot already complete. No requests made.")
            show(attempts, labels)
            return 0
        print(f"Pilot | {model} | {start}/{len(jobs)} complete | up to {min(limit,len(jobs)-start)} new requests")
        print("Evidence folder:", folder, flush=True)
        with client(model) as send:
            for i, job in enumerate(jobs[start:start+limit], start=start):
                if i > start:
                    time.sleep(pause)
                event = dict(job, utc=now(), expected=labels[job["case"]])
                before = time.monotonic()
                try:
                    reply = send(job["prompt"])
                except Exception as exc:
                    code, message = describe_failure(exc)
                    event.update(status="request_error", issue="CF-" + code)
                    print(event["issue"], message)
                else:
                    event.update(reply)
                    event.update(evaluate(job, reply["text"]))
                event["seconds"] = round(time.monotonic() - before, 3)
                attempts.append(event)
                record["summary"] = score(attempts, labels)
                ds.write_json(folder / "pilot.json", record)
                if event["status"] == "request_error":
                    print(job["case"], job["arm"], "saved failure. Reuse --run when ready to retry.")
                    show(attempts, labels)
                    return 1
                verdict = " / ".join(ds.pair(event["validated"])) if event["validated"] else event["issue"]
                print(f"{i+1:02}/{len(jobs)} {job['case']} {job['arm']} | {verdict}", flush=True)
        show(attempts, labels)
        if start + limit < len(jobs):
            print("Paused at the requested limit. Use --run to continue.")
        else:
            print("Pilot complete. Review the saved feedback separately.")
        return 0


def main():
    parser = argparse.ArgumentParser(description="Compare three prompts on ten finalised pilot cases only.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true", help="Send remaining pilot prompts and save results.")
    mode.add_argument("--show", metavar="CASE", help="Print the three prompts offline, e.g. W6-006.")
    parser.add_argument("--limit", type=int, help="Maximum new requests for this invocation (1-30).")
    args = parser.parse_args()
    if args.limit is not None and (not args.run or not 1 <= args.limit <= 30):
        parser.error("--limit requires --run and an integer from 1 to 30")
    prepared = prepare()
    jobs, labels, signature = prepared
    folder = directory()
    if not args.run:
        print("Week 6.2 | Offline preview | 10 finalised pilot cases x 3 prompts | 0 held-out cases")
        print("No Gemini calls, evidence writes or profile changes.")
        if args.show:
            selected = [j for j in jobs if j["case"] == args.show]
            if not selected:
                parser.error("Choose a pilot ID such as W6-006.")
            for j in selected:
                print(j["arm"], ARMS[j["arm"]], j["prompt"], sep="\n")
        data, count = progress(folder, jobs, signature)
        print(f"{count}/30 complete | {30-count} pending")
        if data:
            show(data["attempts"], labels)
            print("Evidence folder:", folder)
        return 0
    from core.llm_client import get_model_name
    return run(folder, prepared, get_model_name(), version("google-genai"), args.limit or 30)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
        print("Pilot paused:", exc)
        raise SystemExit(1)
    except Exception as exc:
        code, message = describe_failure(exc)
        print("CF-" + code, message)
        raise SystemExit(1)
