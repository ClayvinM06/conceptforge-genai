import sqlite3
from contextlib import contextmanager
from pathlib import Path

from core.diagnosis_engine import CATALOG

DB = Path(__file__).resolve().parents[1] / "data" / "sessions" / "q_practice.sqlite3"
PROFILES = ("Guest", "Learner 1", "Learner 2", "Learner 3")


@contextmanager
def database(path=None):
    target = path or DB
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS practice (
                id TEXT PRIMARY KEY, profile TEXT, created TEXT, code TEXT,
                variant INTEGER, verdict TEXT, possible_error TEXT
            )""")
            yield conn
    finally:
        conn.close()


def remember(profile, record, path=None):
    outcome = record["diagnosis"]
    if profile not in PROFILES[1:] or record["review_reason"] or outcome["correctness"] == "uncertain":
        return False
    code, variant = record["question_id"].split("-")
    with database(path) as conn:
        saved = conn.execute("INSERT OR IGNORE INTO practice VALUES (?,?,?,?,?,?,?)", (
            record["id"], profile, record["time_utc"], code, int(variant) - 1,
            outcome["correctness"], outcome["misconception_id"]
        ))
        return saved.rowcount == 1


def history(profile, path=None):
    if profile not in PROFILES[1:]:
        return {}
    summary = {}
    with database(path) as conn:
        rows = conn.execute(
            "SELECT code, variant, verdict, possible_error FROM practice WHERE profile=? ORDER BY rowid",
            (profile,)
        )
        for code, variant, verdict, tag in rows:
            summary[code] = {"attempts": summary.get(code, {}).get("attempts", 0) + 1,
                             "variant": variant, "verdict": verdict, "tag": tag}
    return summary


def recommend(summary):
    review = [c for c in CATALOG if c in summary and summary[c]["verdict"] != "correct"]
    unseen = [c for c in CATALOG if c not in summary]
    pool = review or unseen or list(CATALOG)
    code = min(pool, key=lambda c: summary.get(c, {}).get("attempts", 0))
    if code not in summary:
        return code, 0, "Start a new concept"
    reason = "Revisit the last difficulty" if review else "Practise a less frequent concept"
    return code, 1 - summary[code]["variant"], reason


def clear_history(profile, path=None):
    if profile in PROFILES[1:]:
        with database(path) as conn:
            conn.execute("DELETE FROM practice WHERE profile=?", (profile,))
