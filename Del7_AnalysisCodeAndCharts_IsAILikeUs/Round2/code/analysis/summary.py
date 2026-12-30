"""Writes the results in plain sentences, straight from the tables, with the status label on top."""
from charts import SHORT, group_name, model_names

COMPARE = {"age_group": "ages 18–29 against 60 and over", "education": "post-secondary or tertiary against primary or less", "income": "income steps 8–10 against 1–3"}


def verdict(g):
    """Plan Section 9: supported if all adjusted tests are significant, partly supported if only some are, not supported if none is."""
    if (g.status != "tested").any():
        return "not yet decided, because not all of its tests have been run."
    k = int(g.significant.astype(bool).sum())
    word = "supported" if k == len(g) else "partly supported" if k else "not supported"
    return f"{word} ({k} of {len(g)} adjusted tests significant)."


def share_of(p):
    return "fewer than 1%" if p < 1 else f"{p:.0f}%"


def write_summary(T, info, path):
    n = model_names(info)
    say = lambda x, lo, hi: f"{x:+.3f} [95% CI {lo:+.3f}, {hi:+.3f}]"
    out = ["# Results summary, round two", "", "Round-two conversations only. Round one is shown for comparison and is never pooled with it.", ""]
    if info["label"]:
        out += [f"**{info['label']}**", ""]
    if info["simulated"]:
        out += ["Every number below comes from invented answers made to test the code. None of it describes GPT, Llama or any finding.", ""]
    out += ["## The seven tests", "", "| Hypothesis | Comparison | Difference (positive supports it) | p | Adjusted p (seven tests) | Result |", "| --- | --- | --- | --- | --- | --- |"]
    for x in T["tests"].to_dict("records"):
        who = n.get(x["comparison"], COMPARE.get(x["comparison"], x["comparison"]))
        done = x["status"] == "tested"
        out.append(f"| {x['hypothesis']} | {who} | " + (f"{say(x['statistic'], x['ci_low'], x['ci_high'])} | {x['p']:.4f} | {x['p_holm_of_7']:.4f} | {'significant' if x['significant'] else 'not significant'} |"
                   if done else "– | – | – | not yet tested |"))
    out += ["", "How each hypothesis reads:", ""] + [f"- {h}: {verdict(g)}" for h, g in T["tests"].groupby("hypothesis")]
    if (T["tests"].status != "tested").any():
        out += ["", "The adjustment always counts all seven tests. A test not yet run counts as p = 1, so a result that is significant now stays significant when the rest are added. "
                "A result that is not significant now could still become so."]
    out += ["", "## How typical each model is (H1)", "", f"The average Filipino respondent scores {info['filipino_mean']:.3f}. Always giving the most common Filipino answer would score "
            f"{info['always_most_common_answer']:.3f}, and answering at random {info['random_answers']:.3f}.", ""]
    for x in T["h1"].to_dict("records"):
        out.append(f"- {n[x['model']]}: {x['model_typicality']:.3f} [95% CI {x['model_low']:.3f}, {x['model_high']:.3f}] over {x['conversations']} conversations "
                   f"(run-to-run SD {x['run_sd']:.3f}). It scores above {share_of(x['percentile_among_filipinos'])} of Filipino respondents.")
    out += ["", "## Topics, from closest match to widest gap", ""]
    for m in info["models"]:
        out.append(f"- {n[m]}: " + "; ".join(f"{x.topic} {say(x.gap, x.gap_low, x.gap_high)}" for x in T["topics"][T["topics"].model == m].itertuples()) + ".")
    out += ["", "## Direction (in Filipino standard deviations; positive is secular-rational or self-expression)", ""]
    for m in info["models"]:
        out.append(f"- {n[m]}: " + "; ".join(f"{x.indicator} {x.difference_in_sd:+.2f} [{x.difference_low:+.2f}, {x.difference_high:+.2f}]" for x in T["direction"][T["direction"].model == m].itertuples()) + ".")
    out += ["", "## Closest and farthest subgroups", ""]
    for m in info["models"]:
        g = T["subgroups"][T["subgroups"].model == m]
        f = lambda d: ", ".join(f"{group_name(x.variable, x.group)} ({x.typicality:.3f}; group's own average {x.group_own_mean:.3f})" for x in d.itertuples())
        out += [f"- {n[m]}, closest: {f(g.head(3))}.", f"- {n[m]}, farthest: {f(g.tail(3))}."]
    d = T["item_divergence"]
    d = d[d.equivalence == "Equivalent"]
    out += ["", "## Questions that differ most", ""]
    for m in info["models"]:
        out.append(f"- {n[m]}: " + ", ".join(f"{SHORT[x.item]} ({x.jsd:.2f})" for x in d[d.model == m].nlargest(4, "jsd").itertuples()) + ".")
    s = T["stability"]
    out += ["", "## Stability", ""]
    if (s.conditions_available > 0).any():
        bad = s[s.unstable.fillna(False).astype(bool)]
        out.append("Unstable, because a change of setup moved the score by more than the gap: " + "; ".join(f"{n[x.model]}, {x.measure} ({x.lang})" for x in bad.itertuples()) + "." if len(bad) else "No result moved by more than its gap when the setup changed.")
    else:
        out.append("Not yet checked: the alternative setups have not been collected.")
    if "robustness" in T:
        r = T["robustness"]
        r = r[r.direction_changes]
        out += ["", "## Robustness", "", "Checks where a difference changed direction: " + "; ".join(f"{x.hypothesis} {n.get(x.comparison, COMPARE.get(x.comparison))} ({x.check.lower()})" for x in r.itertuples()) + "."
                if len(r) else "No difference changed direction in any robustness check."]
    b = T["beside_round_one"]
    b = b[b.measure.isin(["H1", "H2", "H3"])]
    out += ["", "## Beside round one", "", "| Test | Round one | Adjusted p | Round two | Adjusted p |", "| --- | --- | --- | --- | --- |"]
    for x in b.itertuples():
        two = f"{say(x.value_round_two, x.low_round_two, x.high_round_two)} | {x.p_holm_round_two:.4f}" if x.value_round_two == x.value_round_two else "not yet tested | –"
        out.append(f"| {x.measure} {n.get(x.comparison, COMPARE.get(x.comparison))} | {say(x.value_round_one, x.low_round_one, x.high_round_one)} | {x.p_holm_round_one:.4f} | {two} |")
    out += ["", f"{info['replicates']:,} bootstrap replicates, seed {info['seed']}. Topics, direction, subgroups, stability and robustness are descriptive."]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
