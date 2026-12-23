import re

STYLES = ("Step by step", "Everyday analogy", "Mathematical")

STEPS = {
    "M01": ("Pick the one state and action being updated.",
            "Set the learning rate to one and see which value replaces that entry.",
            "Which stored next-state estimates could still affect the target?"),
    "M03": ("Identify the immediate reward and the next-state estimate.",
            "Apply the discount factor to the next-state estimate to form the target.",
            "What fraction of the gap to the target does the learning rate close?"),
    "M04": ("Compare the current estimates for the available actions.",
            "Identify the action with the highest estimate.",
            "How could another observation change that ranking or the actual return?"),
    "M05": ("List the state, action, reward and next state from a single experience.",
            "Check whether the transition ended the episode before using a next-state estimate.",
            "Which part of that calculation would require knowing every possible transition?"),
}

ANALOGIES = {
    "M01": ("Imagine rewriting one cell in a spreadsheet using figures from another row.",
            "The selected Q-value changes. Other entries stay in place and can still supply information for the target."),
    "M03": ("Imagine adjusting a budget forecast. You first decide how much future income counts, then how far to revise the old forecast.",
            "The discount factor weights future value. The learning rate controls how far the current estimate moves towards the target."),
    "M04": ("Imagine comparing two bus routes using travel times from just a few trips.",
            "An estimated advantage can change as you observe more trips. The highest Q estimate cannot guarantee the next return."),
    "M05": ("Imagine learning a route from actual journeys without a list of the probabilities for every traffic delay.",
            "Q-learning uses the transition you observed and the values you have stored. It can update without a transition probability table."),
}


def step_guide(code, task):
    if code != "M02":
        return STEPS[code]
    old, alpha, reward, gamma, next_max = task["values"]
    return (
        f"Find the TD target by adding {reward} to {gamma} times {next_max}.",
        f"Subtract the old Q-value of {old} from the target of {task['target']:g}. Keep the sign of the difference.",
        f"Multiply that difference by {alpha} and add the adjustment to {old}. What value should you store?",
    )


def analogy_guide(code, task):
    if code != "M02":
        return ANALOGIES[code]
    old, alpha, *_ = task["values"]
    target = task["target"]
    return (
        f"Imagine standing at the {old} metre mark on a track. The flag is at {target:g} metres. Walk {alpha:.0%} of the way from your mark to the flag.",
        f"Your starting mark is the old Q-value. The flag is the TD target, and the learning rate {alpha:g} sets the fraction of the gap you travel. Where do you stop?",
    )


def formulae(code, variant, task):
    if code == "M02":
        old, alpha, reward, gamma, next_max = task["values"]
        target = task["target"]
        return (
            (f"y = {reward} + {gamma} × {next_max} = {target:g}",
             rf"y = r + \gamma \max_{{a'}}Q(s',a') = {reward} + {gamma}\times {next_max} = {target:g}"),
            (f"Q_new = {old} + {alpha} × ({target:g} - {old})",
             rf"Q_{{\rm new}} = Q + \alpha(y-Q) = {old} + {alpha}({target:g} - {old})"),
        )
    if code == "M01":
        discount = "0.9" if variant else "γ"
        symbol = "0.9" if variant else r"\gamma"
        return (
            (f"y = r + {discount} × max Q_next", rf"y = r + {symbol} \max_{{a'}} Q(s',a')"),
            ("Q_new = Q + 1 × (y - Q) = y", r"Q_{\rm new}=Q+1(y-Q)=y"),
        )
    if code == "M03":
        gamma, alpha = (1, 0.25) if variant else (0, 0.5)
        return (
            (f"y = r + {gamma} × max Q_next", rf"y = r + {gamma}\times\max_{{a'}}Q(s',a')"),
            (f"Q_new = Q + {alpha} × (y - Q)", rf"Q_{{\rm new}}=Q+{alpha}(y-Q)"),
        )
    if code == "M04":
        if variant:
            return (("Q(East) = 15 > 10 = Q(North)", r"\widehat Q(s,\text{East})=15>10=\widehat Q(s,\text{North})"),)
        return (("max Q_next = 20", r"\max_{a'}\widehat Q(s',a')=20"),)
    return (
        ("sample = (s, a, r, s', terminal)", r"\text{sample}=(s,a,r,s',\text{terminal})"),
        ("Q_new = Q + α × (y - Q)", r"Q_{\rm new}=Q+\alpha(y-Q)"),
    )


def style_instructions(code, variant, task, style):
    shared = (
        "Apply the following style only to feedback after deciding the verdict. "
        "Never change the verdict, quotation, final_value or misconception to fit the style. "
        "If uncertain, ignore the style and ask one clarification question. "
        "For a clear answer, relate your explanation to the student's reasoning. "
        "Confirm a correct solution without implying a mistake. For incomplete or incorrect work, "
        "leave the final calculation for the learner. Avoid headings, Markdown and code fences. "
    )
    if style == STYLES[0]:
        return shared + (
            "Write exactly three short numbered lines starting with 1. then 2. then 3. "
            "Use one reasoning step per line. Show each calculation in plain language. Include intermediate values where applicable. "
            "Adapt the following sequence to the answer, ending with a check the learner can make. "
            + " ".join(step_guide(code, task))
        )
    if style == STYLES[1]:
        return shared + (
            "Write two lines. Start the first with Imagine and describe a concrete everyday scene. "
            "Start the second with Here, and explicitly map the scene to the Q-learning terms. "
            "Use the following mapping as a guide. Use your own phrasing and address this learner. "
            + " ".join(analogy_guide(code, task))
        )
    anchors = [plain for plain, _ in formulae(code, variant, task)]
    return shared + (
        "Begin feedback with these exact equation lines in order. Copy the numbers, operators and "
        "variable names unchanged. Then write one short sentence interpreting the equations for this "
        "answer. Use words for that final sentence. Where present, y means the TD target, "
        "Q means the current entry and Q_new means the value to store. Equation lines follow.\n"
        + "\n".join(anchors)
    )


def equation_key(line):
    return "".join(line.split()).replace("−", "-").replace("*", "×")


def presentation(code, variant, task, style, feedback):
    lines = [line.strip() for line in feedback.splitlines() if line.strip()]
    view = {"style": style, "source": "model", "format_check": "matched",
            "lines": lines, "equations_latex": []}
    if style == STYLES[0]:
        parts = re.split(r"(?:^|\s+)(?:\*\*)?([123])[.)](?:\*\*)?\s+", feedback.strip())
        if len(parts) == 7 and not parts[0] and parts[1::2] == ["1", "2", "3"] and all(p.strip() for p in parts[2::2]):
            view["lines"] = [s.strip() for s in parts[2::2]]
            return view
        fallback = step_guide(code, task)
    elif style == STYLES[1]:
        pieces = re.split(r"(?i)\s+here,\s+", feedback.strip(), maxsplit=1)
        if len(pieces) == 2 and pieces[0].lower().startswith("imagine ") and pieces[1].strip():
            view["lines"] = [pieces[0], "Here, " + pieces[1]]
            return view
        fallback = analogy_guide(code, task)
    else:
        pairs = formulae(code, variant, task)
        view["equations_latex"] = [latex for _, latex in pairs]
        required = [equation_key(plain) for plain, _ in pairs]
        if (len(lines) == len(required) + 1
                and [equation_key(s) for s in lines[:-1]] == required
                and not re.search(r"[=<>$\\]", lines[-1]) and any(c.isalpha() for c in lines[-1])):
            view.update(source="model_with_local_equations", lines=[lines[-1]])
            return view
        fallback = {
            "M01": ("At a learning rate of one the selected entry takes the target. Which terms still depend on earlier estimates?",),
            "M02": ("Here y is the target. Subtract the current value from the target to get the signed gap. How much of that gap does the learning rate add to the current Q-value?",),
            "M03": ("The discount factor changes the weight of the next-state estimate in y. The learning rate scales the gap between y and Q.",),
            "M04": ("The hat marks a current estimate. What makes that different from a guaranteed return?",),
            "M05": ("Use the observed reward as y for a terminal step. Otherwise add the discounted maximum next-state estimate. Which quantities came from the sample?",),
        }[code]
    view.update(source="local_guide", format_check="fallback", lines=list(fallback))
    return view
