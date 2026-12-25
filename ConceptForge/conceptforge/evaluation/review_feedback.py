"""Local Streamlit interface for the Week 6.4 review."""
import sqlite3
import sys
from pathlib import Path

import streamlit as st

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from evaluation import feedback_review as review

ERRORS = (OSError, sqlite3.Error, ValueError, TypeError, KeyError)
RUBRIC = {
    "accuracy": ("Factual accuracy", {0: "0 · Misleading", 1: "1 · Minor slip", 2: "2 · Accurate",
                                       "NA": "No factual claim"}),
    "relevance": ("Relevance to this answer", {0: "0 · Misses the point", 1: "1 · Generic", 2: "2 · Specific"}),
    "actionability": ("Useful next step", {0: "0 · Missing or harmful", 1: "1 · Broad", 2: "2 · Concrete"}),
}


def save(study, state, number):
    try:
        mark = {key: st.session_state[f"{number}_{key}"] for key in review.EMPTY}
        review.update(review.directory(), study, state, number, mark)
    except ERRORS as exc:
        st.session_state["save_error"] = str(exc)


def move(number):
    st.session_state["position"] = number


def guide():
    with st.expander("How to score feedback · worked example"):
        st.markdown("""
Judge the **feedback**, even if the student's own answer is wrong. Use all three scales independently.

**Factual accuracy**  
**0** teaches a wrong rule, gives a wrong calculation or falsely endorses an error.  
**1** has a small imprecision that leaves the main rule intact.  
**2** makes accurate claims throughout. Choose **No factual claim** for a pure request for clarification with no checkable claim.

**Relevance**  
**0** addresses the wrong issue or invents a mistake.  
**1** is on topic but generic, or misses an important part of the student's reasoning.  
**2** responds directly to what the student said or what is missing.

**Useful next step**  
**0** gives no usable action or directs the student towards an error.  
**1** gives broad advice without explaining what to do.  
**2** gives a specific, appropriate action or a focused question the learner can answer.

**Practice example**  
A learner says that a learning rate of zero forces the stored value to zero. The reply says,
“Zero learning rate keeps the old value. Substitute zero into the update rule and check which term disappears.”
This earns **2, 2, 2**. It states the correct rule, addresses the exact mistake and provides a concrete check.

If you recognise feedback from earlier analysis, tick the recognition box. Keep personal details out of notes.
Use one review window. You can revise scores until you lock the set.
""")


def locked(study, state):
    st.success("Review locked. Your original ratings are preserved.")
    summary = review.export(review.directory(), study, state)
    for stage, name in (("raw", "Generated feedback"), ("validated", "Feedback after validation")):
        st.subheader(name)
        table = []
        for row in summary:
            if row["stage"] != stage:
                continue
            table.append({"Strategy": row["arm"], "Criterion": RUBRIC[row["criterion"]][0],
                          "0": row["zero"], "1": row["one"], "2": row["two"],
                          "No claim": row["no_claim"], "Unavailable": row["unavailable"],
                          "Top score (%)": row["top_percent"]})
        st.dataframe(table, hide_index=True)
    st.caption("A · Basic    /    B · Structured    /    C · Structured with reference and rubric")
    st.caption("Top score percentages exclude unavailable feedback and, for accuracy, no-claim responses.")
    st.write("The summary and detailed ratings are saved here.")
    st.text(str(review.directory()))
    for name in ("feedback_summary.csv", "feedback_results.json"):
        st.download_button("Download " + name, (review.directory() / name).read_bytes(), file_name=name)


def screen():
    st.set_page_config(page_title="ConceptForge | Feedback review", layout="centered")
    st.caption("CONCEPTFORGE    /    WEEK 6.4    /    OFFLINE")
    st.title("Feedback review")
    if "save_error" in st.session_state:
        st.error("Your last change was not saved. Refresh this page before continuing. " +
                 st.session_state["save_error"])
        return
    study = review.load()
    state = review.read(review.directory(), study)
    if state["locked"]:
        locked(study, state)
        return
    items = study["items"]
    todo = review.pending(study, state)
    done = len(items) - len(todo)
    st.progress(done / len(items))
    st.caption(f"{done} of {len(items)} complete   ·   Each selection saves locally   ·   Strategies hidden")
    if not todo:
        st.success("All items are rated. Check any ratings you want to revise before revealing the strategies.")
        with st.expander("Check ratings and finish", expanded=True):
            st.dataframe([dict(Item=int(i), Accuracy=str(m["accuracy"]), Relevance=m["relevance"],
                               Next=m["actionability"], Recognised=m["recognised"], Note=m["note"])
                          for i in items for m in [state["marks"][i]]], hide_index=True, height=210)
            confirmed = st.checkbox("My ratings are final. I understand locking prevents further edits.", key=f"confirm_{state['revision']}")
            if st.button("Lock ratings and reveal results", disabled=not confirmed, type="primary"):
                review.update(review.directory(), study, state, lock=True)
                st.rerun()
    if "position" not in st.session_state:
        move(todo[0] if todo else "1")
    number = st.session_state["position"]
    index = int(number)
    with st.sidebar:
        st.header("Review items")
        st.selectbox("Jump to item", list(items), key="position")
        st.caption("A completed item has a score for all three criteria. On reopening, the first incomplete item appears.")
        st.write(f"{len(todo)} remaining")
        if todo:
            st.button("First incomplete item", on_click=move, args=(todo[0],))
        st.divider()
        st.caption("Ratings are stored in")
        st.text(str(review.directory()))
        st.caption("No Gemini calls. Learner profiles and the Week 6.3 evidence stay unchanged.")
    guide()
    item = items[number]
    task = review.ds.context(item["question"])
    st.subheader(f"Item {number} · {task['concept']}")
    st.write(task["prompt"])
    if task.get("givens"):
        st.caption(task["givens"])
    with st.container(border=True):
        st.caption("STUDENT RESPONSE")
        st.text(item["answer"])
    with st.expander("Reference solution and marking criteria"):
        st.write(task["reference"])
        st.write(task["rubric"])
    with st.container(border=True):
        st.caption("FEEDBACK TO RATE")
        st.text(item["feedback"])
    current = state["marks"].get(number, review.EMPTY)
    for key, value in current.items():
        st.session_state.setdefault(f"{number}_{key}", value)
    callback = dict(on_change=save, args=(study, state, number))
    for key, (title, labels) in RUBRIC.items():
        st.radio(title, list(labels), format_func=labels.get, index=None, horizontal=True,
                 key=f"{number}_{key}", **callback)
    st.checkbox("I recognise this feedback from an earlier review", key=f"{number}_recognised", **callback)
    st.text_input("Optional note", max_chars=500, key=f"{number}_note",
                  placeholder="What made you choose this score? Press Enter to save.", **callback)
    ready = review.complete(current)
    if ready:
        st.caption("Saved · All three criteria rated")
    else:
        count = sum(current[k] is not None for k in review.DIMENSIONS)
        st.caption(f"{count} of 3 criteria rated" + (" · Draft saved" if number in state["marks"] else ""))
    left, right = st.columns(2)
    left.button("Previous", disabled=index == 1, on_click=move, args=(str(index-1),))
    if todo:
        target = next((i for i in todo if int(i) > index), todo[0])
        right.button("Next unrated item", disabled=not ready, type="primary", on_click=move, args=(target,))
    elif index < len(items):
        right.button("Next item", on_click=move, args=(str(index+1),))


if __name__ == "__main__":
    try:
        screen()
    except ERRORS as error:
        st.error(f"Cannot open or update this review. {error}")
