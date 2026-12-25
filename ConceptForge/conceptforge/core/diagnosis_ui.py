import json
import sqlite3

import streamlit as st

from core.diagnosis_engine import CATALOG, STYLES, exercise, q_update
from core.assessment_feedback import diagnose, hint
from core.learner_model import PROFILES, clear_history, history, recommend, remember

VERDICTS = {"correct": "Correct", "partially_correct": "Partly correct",
            "incorrect": "Needs revision", "uncertain": "More detail needed"}


def lab(task, key):
    with st.expander("What-if lab · Change α and γ"):
        old, alpha, reward, gamma, next_max = task.get("values", [10, 0.5, 4, 0.9, 20])
        st.write(f"Current Q = {old}  ·  reward = {reward}  ·  max next Q = {next_max}")
        left, right = st.columns(2)
        a = left.slider("Learning rate α", 0.0, 1.0, float(alpha), 0.05, key=key+"a")
        g = right.slider("Discount factor γ", 0.0, 1.0, float(gamma), 0.05, key=key+"g")
        target, updated = q_update(old, a, reward, g, next_max)
        left.metric("TD target", f"{target:.2f}")
        right.metric("Updated Q", f"{updated:.2f}", f"{updated-old:+.2f}")
        st.latex(rf"Q_{{new}} = {old} + {a:.2f}({target:.2f} - {old}) = {updated:.2f}")
        st.caption("At α = 0 the entry stays unchanged. At α = 1 it takes the target. Moving these sliders runs Python locally.")


def show_explanation(record):
    view = record.get("explanation")
    if not view:
        st.text(record["diagnosis"]["feedback"])
        return
    with st.container(border=True):
        st.markdown(f"**{view['style']}**")
        if view["source"] == "local_guide":
            st.caption("Local practice guide · Gemini's reply did not follow the requested format.")
        elif view["source"] == "model_with_local_equations":
            st.caption("Gemini interpretation · Equations checked and typeset locally")
        else:
            st.caption("Gemini explanation")
        for equation in view["equations_latex"]:
            st.latex(equation)
        for index, line in enumerate(view["lines"], 1):
            prefix = f"{index}. " if view["style"] == "Step by step" else ""
            st.text(prefix + line)


def report(record, saved):
    outcome = record["diagnosis"]
    tag = outcome["misconception_id"]
    st.divider()
    st.subheader("Feedback withheld" if record.get("validation_issue") else VERDICTS[outcome["correctness"]])
    if tag != "NONE":
        st.warning(f"Possible misconception · {tag}  —  {CATALOG[tag]['misconception']}")
    if outcome["evidence"]:
        st.caption("Quoted from your answer")
        st.text(outcome["evidence"])
    if record.get("final_value_source") == "quoted_answer":
        st.caption("Python read the final Q-value from your quoted answer because Gemini left the field blank.")
    if record["numeric_match"] is not None:
        st.caption("Python checked the reported value  ·  " + ("Matches" if record["numeric_match"] else "Different"))
    if record.get("policy_action") == "local_hint":
        st.caption("Local practice hint · An explanation check flagged the model wording.")
    show_explanation(record)
    if record.get("practice_hint"):
        st.info("Local practice hint · " + record["practice_hint"])
    if record["model"]:
        if record.get("validation_issue"):
            st.caption("The local checks rejected the feedback.")
        elif record["review_reason"] == "off_topic_clarification":
            st.caption("Local clarification · No grade or progress recorded.")
        elif record["review_reason"]:
            st.caption("Local clarification requested after checking the model response.")
        else:
            st.caption(f"Gemini assessment  ·  Model confidence is {outcome['confidence']}  ·  Verify the interpretation.")
    else:
        st.caption("Local check only  ·  No Gemini request")
    if record["review_reason"] == "inconsistent_output":
        code = record.get("validation_issue", "CF-V-UNKNOWN")
        fields = ", ".join(record.get("validation_fields", []))
        st.warning(f"{code} · No grade or progress recorded.")
        if fields:
            st.caption("Fields to review in the model response · " + fields)
    st.write(record["recommended_activity"])
    if saved:
        st.caption("This attempt is saved on this device. The written answer is excluded from the profile.")
    with st.expander("Reference solution"):
        st.write(record["task"]["reference"])
    with st.expander("Experiment record"):
        st.caption("Includes your text, the prompt and the raw model output when available. Review before sharing.")
        if record.get("explanation"):
            st.caption("Format check · " + record["explanation"]["format_check"] + " · Content still requires review.")
            st.text(record["model_response"]["feedback"])
        st.download_button("Download this attempt", json.dumps(record, ensure_ascii=False, indent=2),
                           file_name=f"diagnosis_{record['id']}.json", mime="application/json")


def assessment(topic, difficulty):
    if topic != "Q-learning":
        st.info("Select Q-learning in the sidebar for free-text practice. The other topics support lesson generation.")
        return
    st.subheader("Q-learning practice")
    st.caption("Write your reasoning to get feedback. The difficulty setting changes the explanation level.")
    left, right = st.columns(2)
    profile = left.selectbox("Local profile", PROFILES, key="cf_profile",
                             help="Guest saves no history. The numbered profiles are local slots on a single device.")
    style = right.selectbox("Explain it differently", STYLES, key="cf_style")
    summary = {}
    if profile != "Guest":
        st.caption("Local practice only. Anyone using this app can select these profiles. Only concept, outcome and attempt metadata are saved.")
        try:
            summary = history(profile)
        except (OSError, sqlite3.Error):
            st.error("Could not read the local profile. Switch to Guest to practise without saving.")
            return
    selection = f"practice-{profile}"
    variant_key = selection + "-variant"
    suggestion, alternative, reason = recommend(summary)
    if selection not in st.session_state:
        st.session_state[selection] = suggestion
        st.session_state[variant_key] = alternative
    left, right = st.columns([3, 1])
    code = left.selectbox("Focus", list(CATALOG), format_func=lambda c: CATALOG[c]["concept"], key=selection)
    variant = right.selectbox("Question", [0, 1], format_func=lambda v: ("A", "B")[v], key=variant_key)
    task = exercise(code, variant)
    key = f"{profile}-{code}-{variant}"
    with st.container(border=True):
        st.write(task["prompt"])
        if task.get("givens"):
            st.write(task["givens"])
        with st.expander("Show a hint"):
            st.write(hint(code, variant, task))
            st.caption("Local guidance · No Gemini request or progress update.")
        answer = st.text_area("Explain your reasoning", max_chars=1600, key=key+"-answer",
                              placeholder="Write what you calculated and why you chose that step.")
        st.caption("Gemini receives written explanations. Leave out personal details. Numeric answers are checked locally.")
        submitted = st.button("Check my reasoning", type="primary", key="cf_check")
    signature = (key, answer, difficulty, style)
    if submitted:
        st.session_state.pop("cf_latest", None)
        if not answer.strip():
            st.warning("Write an answer first.")
        else:
            try:
                with st.spinner("Checking your reasoning…"):
                    record = diagnose(code, variant, answer, style, difficulty)
            except Exception as exc:
                from core.diagnosis_errors import describe_failure, safe_location

                category, message = describe_failure(exc)
                st.error(message + " No progress recorded.")
                st.code("CF-" + category + safe_location(exc), language=None)
                with st.expander("Local reference solution"):
                    st.write(task["reference"])
            else:
                saved = False
                try:
                    saved = remember(profile, record)
                    summary = history(profile)
                except (OSError, sqlite3.Error):
                    st.warning("Could not refresh the local profile. Your feedback is available below.")
                st.session_state["cf_latest"] = (signature, record, saved)
    latest = st.session_state.get("cf_latest")
    if latest and latest[0] == signature:
        report(latest[1], latest[2])
    if summary:
        suggestion, alternative, reason = recommend(summary)
        st.caption(reason)
        label = f"Next · {CATALOG[suggestion]['concept']} · {'AB'[alternative]}"

        def go_next():
            st.session_state[selection] = suggestion
            st.session_state[variant_key] = alternative
            st.session_state.pop("cf_latest", None)

        st.button(label, on_click=go_next, key="cf_next")
        with st.expander("My practice history"):
            st.table([{"Concept": CATALOG[c]["concept"], "Attempts": item["attempts"],
                       "Last outcome": VERDICTS[item["verdict"]], "Possible error": item["tag"]}
                      for c, item in summary.items()])
            st.caption("This summary shows your latest clear result for each concept. It cannot establish mastery.")
            if st.checkbox(f"Clear stored attempts for {profile}", key="confirm-"+profile):
                if st.button("Clear this profile", key="reset-"+profile):
                    clear_history(profile)
                    for name in list(st.session_state):
                        if name.startswith((profile+"-", selection, "confirm-"+profile)) or name == "cf_latest":
                            del st.session_state[name]
                    st.rerun()
    lab(task, key)
