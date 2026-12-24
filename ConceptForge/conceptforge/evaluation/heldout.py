"""Week 6.3. Commands without --run never send requests."""
import argparse
import itertools
import sqlite3
import time
from importlib.metadata import version

from evaluation import assessment_dataset as ds
from evaluation import compare_assessment as pilot
from evaluation.assessment_metrics import export
from evaluation.assessment_prompts import ARMS, ORDERS, build_prompt
from core.diagnosis_errors import describe_failure

PROTOCOL = "6.3-test-1"
PLAN_HASH = "207f17f966735be60debf8bd1b8f7eb47cb29adbab5fe50f018d2920d68c3442"
MODEL = "gemini-3.5-flash-lite"


def directory():
    return ds.directory().parents[1] / "Week 6.3" / "Assessment"


def test_plan(rows):
    items = ds.inputs(rows, "test")
    jobs = [dict(case=r["id"], question_id=r["question_id"], arm=arm,
                 prompt=build_prompt(arm, r["question_id"], r["answer"]))
            for r, order in zip(items, itertools.cycle(ORDERS)) for arm in order]
    ds.require(len(jobs) == 120 and ds.fingerprint(jobs) == PLAN_HASH,
               "Question set or prompt plan changed. Check Week 6.1 and 6.2 files.")
    return jobs


def prepare():
    rows, key, digest = ds.load()
    ds.require(digest == pilot.DATASET, "Unexpected dataset. Restore the Week 6.1 version.")
    ds.require(pilot.SETTINGS == dict(temperature=0.2, timeout_ms=90000, attempts=1, output="application/json")
               and pilot.engine.VERSION == "ql-1.4", "Pilot settings or validator changed.")
    jobs = test_plan(rows)
    items = [r for r in rows if r["split"] == "test"]
    folder = ds.directory()
    state = ds.read_state(folder, items, key, digest)
    frozen = ds.verify_final(folder, state, items, key)
    if not frozen:
        return jobs, len(state["first"]), None
    reviewed = {**state["first"], **state["resolved"]}
    labels = {cid: dict(zip(("correctness","misconception_id"), ds.pair(v))) for cid, v in reviewed.items()}
    first = {cid: dict(zip(("correctness","misconception_id"), ds.pair(v))) for cid, v in state["first"].items()}
    manifest = dict(protocol=PROTOCOL, dataset=digest, plan=PLAN_HASH, labels=labels, first=first, model=MODEL,
                    validator=pilot.engine.VERSION, settings=dict(pilot.SETTINGS),
                    schema=ds.fingerprint(pilot.Diagnosis.model_json_schema()))
    return jobs, len(reviewed), manifest


def replay(events, jobs, labels, check_pilot=False):
    results = []
    step = 0
    for event in events:
        ds.require(step < len(jobs), "Extra trial in the log.")
        job = jobs[step]
        ds.require(all(event[k] == v for k, v in job.items()), "Mismatched or repeated trial.")
        expected = labels[job["case"]]
        if check_pilot:
            ds.require(event["expected"] == expected, "Pilot label mismatch.")
        if event["status"] == "request_error":
            ds.require("text" not in event and event["issue"].startswith("CF-"), "Invalid error event.")
            results.append(event)
            continue
        ds.require(event["status"] in (("ok","invalid") if check_pilot else ("returned",)),
                   "Unexpected record type.")
        outcome = pilot.evaluate(job, event["text"])
        if check_pilot:
            ds.require(all(event[k] == value for k, value in outcome.items()), "Pilot replay mismatch.")
        results.append({**event, **outcome, "expected": expected})
        step += 1
    return results, step


def load_progress(folder, jobs, manifest):
    path = folder / "heldout.json"
    if not path.exists():
        return None, [], 0
    data = ds.read_json(path)
    ds.require(manifest and data["manifest"] == manifest, "Study conditions or frozen labels changed.")
    ds.require(data["checksum"] == ds.fingerprint(data["attempts"]), "Evidence file changed. Check backup.")
    results, step = replay(data["attempts"], jobs, manifest["labels"])
    return data, results, step


def run(folder, jobs, manifest, limit, sdk, client=pilot.gemini, pause=5):
    ds.require(manifest is not None, "Finalise the 40 test labels in the review interface before running.")
    ds.require(1 <= limit <= len(jobs), "Choose a limit from 1 to 120.")
    with pilot.writer(folder):
        record, _, start = load_progress(folder, jobs, manifest)
        if start == len(jobs):
            print("Already complete. Use --report for offline analysis.")
            return 0
        if record is None:
            record = dict(manifest=manifest, sdk=sdk, created=pilot.now(), attempts=[])
        ds.require(record["sdk"] == sdk, "SDK changed. Restore the previous version before resuming.")
        print(f"Held-out study | {start}/120 replies saved | up to {min(len(jobs)-start, limit)} requests")
        print("Evidence folder:", folder, flush=True)
        with client(manifest["model"]) as send:
            for index in range(start, min(start + limit, len(jobs))):
                if index > start:
                    time.sleep(pause)
                job = jobs[index]
                event = dict(job, utc=pilot.now())
                before = time.monotonic()
                try:
                    reply = send(job["prompt"])
                except Exception as exc:
                    code, message = describe_failure(exc)
                    event.update(status="request_error", issue="CF-" + code)
                else:
                    event.update(status="returned", text=reply["text"],
                                 model_version=reply.get("model_version"), total_tokens=reply.get("total_tokens"))
                event["seconds"] = round(time.monotonic()-before, 3)
                record["attempts"].append(event)
                record["checksum"] = ds.fingerprint(record["attempts"])
                ds.write_json(folder / "heldout.json", record)
                if event["status"] == "request_error":
                    print(event["issue"], message)
                    print(f"{index}/120 saved. Run again to retry this request.")
                    return 1
                print(f"{index + 1:03}/120 {job['case']} {job['arm']} saved", flush=True)
        print("Complete. Run --report." if start+limit >= len(jobs) else "Batch saved. Reuse --run to continue.")
    return 0


def report(use_pilot):
    if use_pilot:
        jobs, labels, signature = pilot.prepare()
        record, step = pilot.progress(pilot.directory(), jobs, signature)
        ds.require(step == 30 and record["labels"] == labels, "A complete, matching Week 6.2 pilot is required.")
        results, _ = replay(record["attempts"], jobs, labels, check_pilot=True)
        ds.require(pilot.score(results, labels) == record["summary"], "Unexpected saved pilot summary.")
        title = "Pilot"
        meta = {k: record[k] for k in ("protocol","dataset","signature","model","sdk","validator","settings")}
    else:
        jobs, _, manifest = prepare()
        ds.require(manifest, "Test labels are not finalised.")
        record, results, step = load_progress(directory(), jobs, manifest)
        ds.require(step == 120, f"Report requires all 120 replies. Saved so far: {step}.")
        title = "Held-out"
        labels = manifest["labels"]
        meta = dict(manifest, sdk=record["sdk"], checksum=record["checksum"])
    folder = directory() / ("pilot_report" if use_pilot else "test_report")
    versions = sorted({e["model_version"] for e in results if e.get("model_version")})
    meta["served_versions"] = versions
    if len(versions) != 1 or versions[0] != meta["model"]:
        print("Check served model versions before interpretation:", versions)
    report_data = export(folder, title, results, labels, meta)
    print(title, "joint matches (both labels)")
    for row in report_data["scores"]:
        print(row["arm"], row["stage"], f"{row['joint_matches']}/{row['n']}",
              "| unavailable", row["unavailable"])
    print("Offline report:", folder)


def main():
    parser = argparse.ArgumentParser(description="Held-out comparison. Default is a read-only status check.")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--pilot-report", action="store_true", help="Replay the completed pilot locally.")
    actions.add_argument("--report", action="store_true", help="Analyse all 120 returned replies offline.")
    actions.add_argument("--run", action="store_true", help="Explicitly send the next batch to Gemini.")
    parser.add_argument("--limit", type=int, help="Cap new requests including errors. Default 3, maximum 120.")
    args = parser.parse_args()
    if args.limit is not None and (not args.run or not 1 <= args.limit <= 120):
        parser.error("--limit requires --run and a number from 1 to 120")
    if args.pilot_report or args.report:
        report(args.pilot_report)
        return 0
    jobs, count, manifest = prepare()
    if not args.run:
        _, _, step = load_progress(directory(), jobs, manifest)
        print("Week 6.3 | Offline preview | 40 held-out cases x 3 strategies")
        print(f"Review | {count}/40 saved |", "finalised" if manifest else "draft")
        print(f"Run | {step}/120 saved | {120-step} pending")
        print("No Gemini calls, evidence writes or profile changes.")
        return 0
    ds.require(manifest, "Finalise the 40 held-out labels before using --run.")
    from core.llm_client import get_model_name
    ds.require(get_model_name() == MODEL, f"Expected the pilot model {MODEL}. Check GEMINI_MODEL.")
    return run(directory(), jobs, manifest, args.limit or 3, version("google-genai"))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        print("Study paused:", exc)
        raise SystemExit(1)
    except Exception as exc:
        code, message = describe_failure(exc)
        print("CF-" + code, message)
        raise SystemExit(1)
