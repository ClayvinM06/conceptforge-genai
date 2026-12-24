"""Run with python -m streamlit run evaluation/review_assessment.py."""
import sys
from pathlib import Path

import streamlit as st

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from evaluation import assessment_dataset as ds

NAMES = dict(correct="Correct", partially_correct="Partially correct",
             incorrect="Incorrect", uncertain="Uncertain")


def describe(label):
    return NAMES[label["correctness"]] + " · " + label["misconception_id"]


def review():
    st.set_page_config(page_title="ConceptForge | Assessment review", layout="centered")
    rows, key, digest = ds.load()
    folder = ds.directory()
    st.caption("CONCEPTFORGE   /   WEEK 6.1")
    st.title("Review the assessment dataset")
    st.write("Read each fictional answer as a marker. Judge the reasoning, then decide whether "
             "there is evidence for the specific misconception.")
    split = st.radio("Response set", ["pilot", "test"], format_func=lambda s:
                     "Pilot · 10" if s == "pilot" else "Held-out test · 40", horizontal=True)
    items = [r for r in rows if r["split"] == split]
    state = ds.read_state(folder, items, key, digest)
    first, resolved = state["first"], state["resolved"]
    frozen = ds.verify_final(folder, state, items, key)
    complete = len(first) == len(items)
    differences = ds.conflicts(items, state, key) if complete else []
    st.progress(len(first) / len(items))
    st.caption(f"{len(first)} of {len(items)} judgements saved on this computer · No Gemini requests")
    with st.expander("Marking guide and storage"):
        st.markdown("""
- **Correct** · Answers the question and explains the required reasoning.
- **Partially correct** · Makes a meaningful correct step but leaves part unfinished.
- **Incorrect** · Endorses a wrong rule or makes a clear calculation error.
- **Uncertain** · Gives too little evidence, a guess, an unresolved contradiction or an unrelated response.

Select the misconception only when the student endorses it. Use NONE for omissions,
unrelated errors and statements that reject the misconception. Correct and uncertain
responses always use NONE. A wrong answer alone cannot establish a misconception.

Save each judgement before leaving the page. Once the last response in a set is saved,
the first pass closes and any differences with the AI-drafted labels appear.
Your original decisions stay in the review record. Resolve differences on their merits.
Use a single review window. Keep notes free of personal details.
""")
        st.text(str(folder))
        st.caption("Dataset " + digest[:12])
    if frozen:
        st.success(f"{split.capitalize()} labels finalised. No further changes will be saved for this set.")
        st.text(str(folder / f"{split}_final.json"))
        if split == "pilot":
            st.write("Keep prompt development on the pilot. Review the held-out set before evaluating it.")
        return
    if complete:
        st.subheader("Compare judgements")
        st.write(f"{len(items) - len(differences)} of {len(items)} first-pass judgements matched "
                 "the draft on both labels. This measures agreement with the draft only.")
        remaining = [r for r in differences if r["id"] not in resolved]
        if not remaining:
            st.write("All differences resolved. Check the decisions below before locking this set.")
            st.dataframe([{"Case": r["id"], "First judgement": describe(first[r["id"]]),
                           "Final judgement": describe(resolved.get(r["id"], first[r["id"]])),
                           "Note": resolved.get(r["id"], first[r["id"]])["note"]} for r in items],
                         hide_index=True)
            if st.button("Finalise " + split + " labels", key="final_" + split, type="primary"):
                ds.finalise(folder, items, key, state)
                st.rerun()
            if not differences:
                return
        else:
            st.write(f"{len(remaining)} differences to review. Either judgement may need changing.")
        pool = differences
    else:
        remaining = [r for r in items if r["id"] not in first]
        pool = items
    by_id = {r["id"]: r for r in pool}
    stage = "resolve" if complete else "mark"
    choices = list(by_id)
    next_id = remaining[0]["id"] if remaining else choices[0]
    cid = st.selectbox("Case", choices, index=choices.index(next_id),
                       key=f"{split}_{stage}_{len(first)}_{len(resolved)}")
    row = by_id[cid]
    qid = row["question_id"]
    code = qid[:3]
    task = ds.context(qid)
    st.subheader(task["concept"] + " · " + ("A" if qid.endswith("-1") else "B"))
    st.write(task["prompt"])
    if "givens" in task:
        st.write(task["givens"])
    with st.container(border=True):
        st.caption("STUDENT RESPONSE")
        st.write(row["answer"])
    with st.expander("Reference solution and marking criteria"):
        st.write(task["reference"])
        st.write(task["rubric"])
    st.write(f"**{code}** · " + task["misconception"])
    old = (resolved if complete else first).get(cid)
    if complete:
        st.write("**Your first judgement** · " + describe(first[cid]))
        if first[cid]["note"]:
            st.write(first[cid]["note"])
        st.write("**AI-drafted judgement** · " + describe(key[cid]))
        st.write(key[cid]["rationale"])
    with st.form(stage + "_" + cid):
        tags = ["NONE", code]
        verdict = st.radio("How would you assess the reasoning?", list(NAMES),
                           index=list(NAMES).index(old["correctness"]) if old else None,
                           format_func=NAMES.get, horizontal=True)
        tag = st.radio("Which misconception does the response support?", tags,
                       index=tags.index(old["misconception_id"]) if old else None, horizontal=True)
        note = st.text_input("Reason for the final decision" if complete else "Notes (optional)",
                             value=old["note"] if old else "", max_chars=500)
        if st.form_submit_button("Save resolution" if complete else "Save and continue", type="primary"):
            if not verdict or not tag:
                st.warning("Choose both a judgement and a misconception label.")
            elif tag != "NONE" and verdict in ("correct", "uncertain"):
                st.warning("Choose NONE for a correct or uncertain answer.")
            elif complete and not note.strip():
                st.warning("Add a short reason for your decision.")
            else:
                ds.save(folder, items, key, state, cid, ds.decision(row, verdict, tag, note))
                st.rerun()


if __name__ == "__main__":
    try:
        review()
    except (ValueError, OSError) as exc:
        st.error(f"Review paused. {exc}")
