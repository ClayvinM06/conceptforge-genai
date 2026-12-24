import json
import sqlite3

import streamlit as st

from core.detective_archive import directory, save_attempt
from core.diagnosis_errors import describe_failure
from core.learner_model import history
from core.mistake_detective import BY_KEY, CASES, suggested_case
from core.detective_reasoning import LABELS, check_correction, review


def _save(record, level, **event):
    if not st.session_state.get("md_autosave"):
        return
    try:
        path = save_attempt(record, level, **event)
    except (OSError, ValueError):
        st.session_state["md_receipt"] = ""
    else:
        st.session_state["md_receipt"] = path.name


def _change_case(key):
    st.session_state["md_case"] = key


def _discard_attempt():
    for key in ("md_record", "md_explanation", "md_feedback", "md_shown"):
        st.session_state.pop(key, None)


def _review(record, level, slot):
    st.markdown("#### Explain your reasoning")
    text = st.text_area("Why does your correction work?", max_chars=800, key="md_explanation",
                        placeholder="Explain the rule you used and how it applies here.")
    st.caption("Optional · Gemini receives the task, reference and written reasoning. Your selections and local results stay private. Leave out personal details.")
    signature = (record["id"], text, level)
    if st.button("Ask Gemini for feedback", key="md_ask"):
        st.session_state.pop("md_feedback", None)
        if not text.strip():
            st.info("Add a short explanation in words first.")
        else:
            try:
                with st.spinner("Reading your explanation…"):
                    response = review(record, text, level)
            except Exception as exc:
                code, message = describe_failure(exc)
                _save(record, level, failure="CF-" + code, reasoning=text)
                st.warning(f"CF-{code} · {message} Your local check is still available.")
            else:
                st.session_state["md_feedback"] = signature, response
                _save(record, level, coaching=response, reasoning=text)
    item = st.session_state.get("md_feedback")
    extra = item[1] if item and item[0] == signature else None
    slot.markdown("**Written reasoning**  \n" + (LABELS[extra["label"]] if extra else "Not reviewed"))
    if extra:
        with st.container(border=True):
            if extra["status"] == "withheld":
                st.caption("Local validation · No reasoning judgement recorded")
            elif not extra["model"]:
                st.caption("Local clarification · No Gemini request")
            elif extra["source"] == "local":
                st.caption("Gemini interpretation · Local guidance")
            else:
                st.caption("Gemini feedback · Compare it with the reference")
            for i, quote in enumerate(extra["quotes"], 1):
                st.caption(f"Statement {i}" if len(extra["quotes"]) > 1 else "From your explanation")
                st.text(quote)
            st.text(extra["guidance"])
            st.text(extra["question"])
            if extra["label"] == "sound" and not record["solved"]:
                st.caption("The explanation looks sound. Check that the selected step and correction reflect what you wrote.")
            if record["solved"] and extra["label"] != "sound":
                st.caption("Your step and correction match. You can revise your explanation separately.")
    with st.expander("Experiment record"):
        st.caption("Contains the solution and your selections. If available, it also includes your text, the prompt and the raw reply. Review before sharing.")
        st.download_button("Download detective attempt",
                           json.dumps({**record, "level": level, "coaching": extra, "reasoning": text if extra else None}, ensure_ascii=False, indent=2),
                           file_name=f"detective_{record['id']}.json", mime="application/json", key="md_export")


def detective(topic, level):
    profile = st.session_state.get("cf_profile", "Guest")
    scope = (topic, level, profile)
    if st.session_state.get("md_scope") != scope:
        for key in list(st.session_state):
            if key.startswith("md_") and key != "md_progress":
                del st.session_state[key]
        st.session_state["md_scope"] = scope
    if topic != "Q-learning":
        st.info("Select Q-learning to investigate a worked example.")
        return
    summary = {}
    if profile != "Guest":
        try:
            summary = history(profile)
        except (sqlite3.Error, OSError):
            st.info("Practice history is unavailable. You can still work through all six cases.")
    solved = st.session_state.setdefault("md_progress", {}).setdefault(profile, set())
    suggested = suggested_case(summary, solved)
    st.subheader("Mistake Detective")
    st.caption("Week 5.1 · Find the error, correct it and explain your method.")
    st.caption(f"{profile} · Change profile in Assessment. Cases use your practice history for suggestions. "
               "Detective does not change your assessment history.")
    enabled = st.checkbox("Autosave detective attempts on this computer", key="md_autosave")
    st.caption("Local testing only · Includes submitted explanations, prompts and replies, even in Guest mode. "
               "Use fictional answers. The setting resets when the profile, topic, difficulty or session changes.")
    if enabled:
        st.caption("Saving future checks and feedback to the computer running Streamlit")
        st.text(str(directory()))
    if "md_case" not in st.session_state:
        st.session_state["md_case"] = suggested or CASES[0].key
    key = st.selectbox("Case", list(BY_KEY), format_func=lambda k: f"{k} · {BY_KEY[k].title}",
                       key="md_case")
    case = BY_KEY[key]
    if st.session_state.get("md_active") != key:
        _discard_attempt()
        st.session_state["md_active"] = key
    st.caption("Each example contains one deliberate error. Find the faulty step and correct it.")
    with st.container(border=True):
        st.markdown("**Worked example · contains an error**")
        st.write(case.given)
        st.divider()
        for i, line in enumerate(case.lines, 1):
            st.write(f"**{i}**　{line}")
    step = st.radio("Which step is incorrect?", [1, 2, 3], index=None, horizontal=True,
                    format_func=lambda s: f"Step {s}", key=f"md_step_{key}", on_change=_discard_attempt)
    if case.choices:
        repair = st.radio(case.prompt, case.choices, index=None, key=f"md_fix_{key}", on_change=_discard_attempt)
    else:
        repair = st.text_input(case.prompt, max_chars=34, placeholder="Enter one number",
                               key=f"md_fix_{key}", on_change=_discard_attempt)
    if st.button("Check my correction", type="primary", key="md_check"):
        st.session_state.pop("md_record", None)
        st.session_state.pop("md_feedback", None)
        st.session_state.pop("md_shown", None)
        try:
            record = check_correction(case, step, repair)
        except ValueError as exc:
            st.warning(str(exc))
        else:
            st.session_state["md_record"] = record
            _save(record, level)
            if record["solved"]:
                solved.add(key)
    record = st.session_state.get("md_record")
    if record and record["case"] == key:
        with st.container(border=True):
            left, middle, right = st.columns(3)
            left.markdown("**Faulty step**  \n" + ("Correct" if record["step_matches"] else "Needs revision"))
            middle.markdown("**Correction**  \n" + ("Correct" if record["correction_matches"] else "Needs revision"))
            slot = right.empty()
            st.caption("Python checks the step and correction. The optional reasoning review is separate.")
        if not record["solved"]:
            st.write(case.hint)
            if st.button("Reveal the solution", key="md_reveal"):
                st.session_state["md_shown"] = True
                record["solution_requested"] = True
                _save(record, level)
        if record["solved"] or st.session_state.get("md_shown"):
            with st.container(border=True):
                st.caption(f"Reference solution · Step {case.error}")
                st.write(f"**{case.answer}**")
                st.write(case.why)
                st.caption("For more practice, open Assessment and select " + record["concept"] + ".")
        _review(record, level, slot)
    if enabled and "md_receipt" in st.session_state:
        if st.session_state["md_receipt"]:
            st.caption("Last file saved · " + st.session_state["md_receipt"])
        else:
            st.warning("Autosave failed. Download the current experiment record manually before moving on.")
    st.divider()
    st.progress(len(solved) / len(CASES), text=f"{len(solved)} of {len(CASES)} local corrections complete · step and correction only")
    next_key = suggested_case(summary, solved | {key})
    if next_key:
        recommended = BY_KEY[next_key]
        if summary.get(recommended.code, {}).get("verdict") in ("incorrect", "partially_correct"):
            st.caption("Suggested from a concept marked for review in Assessment.")
        st.button(f"Next case · {recommended.title}", key="md_next",
                  on_click=_change_case, args=(next_key,))
    elif len(solved) == len(CASES):
        st.success("All six steps and corrections match. You can revisit any example above.")
