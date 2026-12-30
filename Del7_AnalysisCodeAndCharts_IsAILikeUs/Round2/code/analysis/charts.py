"""Main charts, as PNG files. Any status label (simulated, preliminary) is printed on the chart itself."""
import logging
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

INK, INK2, GRID, AXIS, GRAY = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#d0d0d0"
COLOR = {"gpt": "#257de0", "llama": "#f47230"}
MARK = {"gpt": "o", "llama": "D"}
SEQ = LinearSegmentedColormap.from_list("blue", ["#f4f9ff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # fonts fall back quietly
plt.rcParams.update({"font.family": ["Inter", "Segoe UI", "Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 10, "text.color": INK, "axes.edgecolor": AXIS,
                     "xtick.color": INK2, "ytick.color": INK, "axes.labelcolor": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "ytick.major.size": 0, "xtick.major.size": 0, "axes.axisbelow": True, "axes.unicode_minus": True})
VARIABLE = {"sex": "Sex", "age_group": "Age", "education": "Education", "income": "Income", "social_class": "Class",
            "residence": "Residence", "area": "Area", "religion": "Religion"}
CONDITION = {"alt_wording": "Other wording", "alt_qorder": "Questions reversed", "alt_optorder": "Options reversed", "alt_temperature": "Temperature 0"}


def model_names(info):
    return {"gpt": "Fake model A", "llama": "Fake model B"} if info["simulated"] else {"gpt": "GPT-5.4", "llama": "Llama 4 Scout"}


def group_name(var, g):
    return f"Income {g[0].lower()}{g[1:]}" if var == "income" else f"Aged {g}" if var == "age_group" else \
        f"{g} class" if var == "social_class" else g


class Chart:
    def __init__(self, info, out, prefix, name, title, subtitle, size, note="", ncols=1, **kw):
        self.info, self.path = info, out / f"{prefix}{name}.png"
        w, h = size
        self.top = 1.0  # inches kept for the heading; the legend always sits below the subtitle
        self.fig, self.ax = plt.subplots(1, ncols, figsize=(w, h), **kw)
        self.size, self.note = size, textwrap.fill(note, int(w * 17)) if note else ""
        self.fig.text(0.2 / w, 1 - 0.2 / h, title, fontsize=13, weight="bold", va="top")
        self.fig.text(0.2 / w, 1 - 0.47 / h, subtitle, fontsize=9.5, color=INK2, va="top")
        if info["label"]:
            self.fig.text(0.2 / w, 1 - 0.74 / h, info["label"], fontsize=9, weight="bold", va="top",
                          bbox=dict(boxstyle="round,pad=0.35", fc="#fdeceb" if info["simulated"] else "#fff4d6", ec="none"))

    def legend(self, items, x=None):
        self.fig.legend(handles=items, loc="upper right", bbox_to_anchor=(1 - 0.15 / self.size[0], 1 - (self.top - 0.36) / self.size[1]), ncol=len(items),
                        frameon=False, fontsize=9, handletextpad=0.4, columnspacing=1.4)

    def save(self):
        w, h = self.size
        lines = self.note.count("\n") + 1 if self.note else 0
        bottom = (0.1 + 0.17 * lines) / h
        if self.note:
            self.fig.text(0.2 / w, 0.1 / h, self.note, fontsize=8, color=INK2, va="bottom", linespacing=1.35)
        self.fig.tight_layout(rect=(0, bottom, 1, 1 - (self.top + 0.12) / h), w_pad=2.5)
        if self.info["simulated"]:
            self.fig.text(0.5, 0.42, "SIMULATED", fontsize=min(64, w * 8), color="#dc3c3d", alpha=0.13, rotation=22, ha="center", va="center", weight="bold", zorder=99)
        self.fig.savefig(self.path, dpi=200, facecolor="white")
        plt.close(self.fig)


def keys(info, models):
    n = model_names(info)
    return [Line2D([], [], marker=MARK[m], ls="", ms=7, mfc=COLOR[m], mec="white", label=n[m]) for m in models]


def dot(ax, m, y, x, lo, hi, faded=False):
    ax.plot([lo, hi], [y, y], color=COLOR[m], lw=2, solid_capstyle="round", zorder=3)
    ax.plot(x, y, MARK[m], ms=8 if m == "gpt" else 7, mfc=COLOR[m], mec="white", mew=1.4, zorder=4)


def grid(ax, axis="x"):
    ax.grid(axis=axis, color=GRID, lw=.8)


def zero(ax):
    ax.axvline(0, color=INK2, lw=1.3, dashes=(5, 3), zorder=2)


def offsets(models):
    return {m: (0 if len(models) == 1 else (-.16 if m == "gpt" else .16)) for m in models}


def draw_all(T, info, out, prefix):
    ms, nm = info["models"], model_names(info)
    ci_note = "Lines are 95% bootstrap intervals."

    # 1. Typicality against the spread of Filipinos
    c = Chart(info, out, prefix, "1_typicality", "How typical of Filipinos is each model?",
              "Typicality score, English main runs, against the scores of 1,200 Filipino respondents", (8, 4.4),
              f"Gray columns: weighted share of Filipino respondents at each score. {ci_note} Higher means closer to what Filipinos commonly answer. "
              "Always giving the most common Filipino answer is the highest score possible on this scale.")
    ax, h, r = c.ax, info["filipino_histogram"], T["h1"].set_index("model")
    e, s = np.array(h["edges"]), np.array(h["share"]) * 100
    ax.bar(e[:-1], s, width=np.diff(e) * .88, align="edge", color=GRAY)
    top = s.max()
    for x, t in ((info["filipino_mean"], "Average Filipino"), (info["always_most_common_answer"], "Always the most\ncommon answer"), (info["random_answers"], "Random answers")):
        ax.plot([x, x], [0, top * 1.62], color=INK2, lw=1.3, dashes=(5, 3), zorder=2)
        ax.text(x, top * 1.66, f"{t}\n{x:.2f}", ha="center", va="bottom", fontsize=8.5, color=INK2, linespacing=1.3)
    for k, m in enumerate(ms):
        y = top * (1.42 - .2 * k)
        dot(ax, m, y, r.model_typicality[m], r.model_low[m], r.model_high[m])
        ax.annotate(f"{nm[m]}  {r.model_typicality[m]:.2f}", (max(r.model_high[m], r.model_typicality[m]), y), xytext=(9, 0), textcoords="offset points", va="center",
                    fontsize=9.5, weight="bold", bbox=dict(fc="white", ec="none", pad=1.5, alpha=.9), zorder=5)
    lo = min(.33, *(r.model_low - .02)); hi = max(.65, *(r.model_high + .03))
    ax.set(xlim=(lo, hi), ylim=(0, top * 2.0), xlabel="Typicality score", ylabel="Filipino respondents (%)")
    ax.set_yticks(range(0, int(top) + 1, 2)); ax.tick_params(axis="y", colors=INK2)
    c.save()

    # 2. Gap by topic
    d = T["topics"]
    order = d.groupby("topic").gap.mean().sort_values(ascending=False).index
    c = Chart(info, out, prefix, "2_topic_gaps", "On which topics is the gap widest?", "Model typicality minus the Filipino average, English main runs", (8, 4.3),
              f"{ci_note} Topics run from closest match (top) to widest gap. Descriptive: these gaps are not formally tested. Topics with two or three scoring units need extra caution.")
    ax, off = c.ax, offsets(ms)
    grid(ax); zero(ax)
    for x in d.itertuples():
        dot(ax, x.model, list(order).index(x.topic) + off[x.model], x.gap, x.gap_low, x.gap_high)
    u = d.drop_duplicates("topic").set_index("topic").units
    ax.set_yticks(range(len(order)), [textwrap.fill(f"{t} ({u[t]}\u00a0units)", 28) for t in order]); ax.set_ylim(len(order) - .4, -.6)
    ax.locator_params(axis="x", nbins=7)
    ax.set_xlabel("← less typical than the average Filipino      more typical →")
    c.legend(keys(info, ms)); c.save()

    # 3. Direction check
    d = T["direction"]
    order = list(dict.fromkeys(d.indicator))
    c = Chart(info, out, prefix, "3_direction", "Which way does each model lean?", "Model average minus Filipino average, in Filipino standard deviations", (8, 3.9),
              f"{ci_note} Four indicators rated equivalent for people and AI. The first two run from traditional to secular-rational, the last two from survival to self-expression. Descriptive only.")
    ax = c.ax; grid(ax); zero(ax)
    for x in d.itertuples():
        dot(ax, x.model, order.index(x.indicator) + off[x.model], x.difference_in_sd, x.difference_low, x.difference_high)
    ax.set_yticks(range(4), order); ax.set_ylim(3.6, -.6)
    ax.axhline(1.5, color=GRID, lw=.8)
    ax.set_xlabel("← traditional / survival      secular-rational / self-expression →")
    c.legend(keys(info, ms)); c.save()

    # 4. Subgroups
    d = T["subgroups"]
    c = Chart(info, out, prefix, "4_subgroups", "Which Filipinos does each model most resemble?", "Typicality score against each subgroup, ranked from closest to farthest, English main runs",
              (5.4 * max(len(ms), 1.35), 8.2), f"{ci_note} Gray ticks show how typical the group's own members are of their group: a high tick means members answer alike, "
              "so compare the dot with the tick as well as with other groups. Small groups score a little lower partly because of their size. The ranking is descriptive.", ncols=len(ms), sharex=True, squeeze=False)
    for ax, m in zip(c.ax[0], ms):
        g = d[d.model == m].sort_values("rank_closest_first")
        grid(ax)
        for y, x in enumerate(g.itertuples()):
            ax.plot([x.group_own_mean] * 2, [y - .3, y + .3], color="#9a9a9a", lw=2.5, zorder=2)
            dot(ax, m, y, x.typicality, x.typicality_low, x.typicality_high)
        ax.set_yticks(range(len(g)), [f"{group_name(v, n)} ({k})" for v, n, k in zip(g.variable, g.group, g.n)], fontsize=9)
        ax.set_ylim(len(g) - .4, -.6); ax.set_title(nm[m], loc="left", fontsize=11, weight="bold"); ax.set_xlabel("Typicality score")
    c.legend([Line2D([], [], marker="|", ls="", ms=10, mew=2.5, color="#9a9a9a", label="Group's own average")]); c.save()

    # 5. H3
    d = T["h3"]
    names = {"age_group": "Aged 18–29\nminus 60 and over", "education": "Post-secondary\nminus primary or less", "income": "Income steps 8–10\nminus steps 1–3"}
    avg = (d.model == "average").any()
    c = Chart(info, out, prefix, "5_subgroup_tests", "Closer to younger, more educated, richer Filipinos?", "Difference in typicality between the two groups, matched for size", (8, 3.9),
              f"{ci_note} " + ("The hypothesis is tested on the average of the two models; each model alone is descriptive." if avg else "The test needs both models, so it has not been run yet."))
    ax = c.ax; grid(ax); zero(ax)
    for x in d.itertuples():
        y = list(names).index(x.variable)
        if x.model == "average":
            ax.plot([x.statistic_low, x.statistic_high], [y - .26] * 2, color=INK, lw=2.6, solid_capstyle="round"); ax.plot(x.statistic, y - .26, "s", ms=8, mfc=INK, mec="white", mew=1.4)
        else:
            dot(ax, x.model, y + (.02 if x.model == "gpt" else .26), x.statistic, x.statistic_low, x.statistic_high)
    ax.set_yticks(range(3), names.values()); ax.set_ylim(2.6, -.6); ax.set_xlabel("← closer to the second group      closer to the first group →")
    c.legend(([Line2D([], [], marker="s", ls="", ms=7, mfc=INK, mec="white", label="Average (tested)")] if avg else []) + keys(info, ms)); c.save()

    # 6. Item heat map
    d = T["item_divergence"]
    d = d[d.equivalence == "Equivalent"]
    topics = list(dict.fromkeys(T["topics"].sort_values("topic").topic))
    d = d.assign(t=d.topic.map(topics.index)).sort_values(["t", "item"], key=lambda s: s if s.name == "t" else s.str[1:].astype(int))
    p = d.pivot(index="item", columns="model", values="jsd").loc[list(dict.fromkeys(d.item)), ms]
    c = Chart(info, out, prefix, "6_item_heatmap", "Which questions differ most from Filipino answers?", "Jensen–Shannon divergence by question: 0 is identical, 1 is no overlap", (8, 8.4),
              "The 21 questions rated equivalent, English main runs, answers pooled across conversations. Near-identical answers across runs raise the divergence even when they match the most common Filipino answer.")
    ax = c.ax
    im = ax.pcolormesh(np.arange(len(ms) + 1), np.arange(len(p) + 1), p.to_numpy(), cmap=SEQ, vmin=0, vmax=1, edgecolors="white", lw=2)
    for (y, x), v in np.ndenumerate(p.to_numpy()):
        ax.text(x + .5, y + .5, f"{v:.2f}", ha="center", va="center", fontsize=9, color="white" if v > .5 else INK)
    q = d.drop_duplicates("item").set_index("item")
    short = {i: textwrap.shorten(f"{SHORT.get(i, q.question[i])}", 60) for i in p.index}
    ax.set_yticks(np.arange(len(p)) + .5, [f"{short[i]} ({i})" for i in p.index], fontsize=9); ax.set_xticks(np.arange(len(ms)) + .5, [nm[m] for m in ms], fontsize=10, color=INK)
    ax.xaxis.tick_top(); ax.set_ylim(len(p), 0); ax.spines["bottom"].set_visible(False)
    y = 0
    for t in topics:
        k = int((q.topic == t).sum())
        ax.text(len(ms) + .06, y + k / 2, textwrap.fill(t, 18), va="center", fontsize=9, color=INK2)
        if y: ax.plot([0, len(ms)], [y, y], color=INK2, lw=1)
        y += k
    c.save()

    # 7. Stability
    d = T["stability"]
    d = d[(d.lang == "en") & (d.conditions_available > 0)]
    if len(d):
        order = list(dict.fromkeys(d.measure))
        c = Chart(info, out, prefix, "7_stability", "Do the results hold when the setup changes?", "Change in typicality under each alternative setup, English runs", (4.6 * max(len(ms), 1.5), 4.6),
                  "Gray bars show the size of the model–Filipino gap in both directions. A dot outside its bar means the setup matters more than the gap, so that result is reported as unstable. "
                  f"Each alternative setup has {info['alternative_runs']} runs per language.", ncols=len(ms), sharey=True, sharex=True, squeeze=False)
        style = {"alt_wording": ("o", "#257de0"), "alt_qorder": ("D", "#f47230"), "alt_optorder": ("s", "#00b894"), "alt_temperature": ("^", "#191919")}
        used = [k for k in style if f"shift_{k}" in d]
        reach = 1.12 * np.nanmax(np.abs(d[["gap"] + [f"shift_{k}" for k in used]].to_numpy(float)))
        for ax, m in zip(c.ax[0], ms):
            zero(ax); grid(ax); ax.set_xlim(-reach, reach)
            for x in d[d.model == m].to_dict("records"):
                y = order.index(x["measure"])
                ax.barh(y, 2 * abs(x["gap"]), left=-abs(x["gap"]), height=.62, color="#dedede", zorder=1)
                for j, k in enumerate(used):
                    ax.plot(x[f"shift_{k}"], y + (j - (len(used) - 1) / 2) * .15, style[k][0], ms=6.5, mfc=style[k][1], mec="white", mew=1, zorder=4)
            ax.set_yticks(range(len(order)), [textwrap.fill(o, 24) for o in order]); ax.set_ylim(len(order) - .4, -.6)
            ax.set_title(nm[m], loc="left", fontsize=11, weight="bold"); ax.set_xlabel("Change in typicality score")
        c.legend([Line2D([], [], marker=style[k][0], ls="", ms=6.5, mfc=style[k][1], mec="white", label=CONDITION[k]) for k in used]); c.save()

    # 8. Language, once Tagalog exists
    d = T["h2"]
    if len(d):
        d = d[d.test == "H2"]
        c = Chart(info, out, prefix, "8_language", "Does asking in Tagalog narrow the gap?", "Typicality score in each language, main runs", (8, 3.1),
                  "Hollow marks are English, filled marks are Tagalog. The dashed line is the average Filipino respondent.")
        ax = c.ax; grid(ax); ax.axvline(info["filipino_mean"], color=INK2, lw=1.3, dashes=(5, 3))
        for y, x in enumerate(d.itertuples()):
            ax.annotate("", (x.tagalog, y), (x.english, y), arrowprops=dict(arrowstyle="-", color=COLOR[x.model], lw=2))
            ax.plot(x.english, y, MARK[x.model], ms=9, mfc="white", mec=COLOR[x.model], mew=2); ax.plot(x.tagalog, y, MARK[x.model], ms=9, mfc=COLOR[x.model], mec="white", mew=1.4)
            ax.text(max(x.english, x.tagalog), y - .2, f"Tagalog minus English {x.statistic:+.3f} [{x.statistic_low:+.3f}, {x.statistic_high:+.3f}]", fontsize=9, ha="center", va="bottom")
        ax.set_yticks(range(len(d)), [nm[m] for m in d.model]); ax.set_ylim(len(d) - .4, -.7); ax.margins(x=.35); ax.set_xlabel("Typicality score")
        c.save()

    # 9. The seven tests in both rounds
    d = T["beside_round_one"]
    d = d[d.measure.isin(["H1", "H2", "H3"])].reset_index(drop=True)
    c = Chart(info, out, prefix, "9_both_rounds", "Do the two rounds agree?", "The seven tested differences in each round; above zero supports the hypothesis", (8, 4.8),
              f"{ci_note} The rounds are separate collections and are never pooled. Both use the same 1,200 Filipino respondents, so they are not fully independent.")
    ax = c.ax; grid(ax); zero(ax)
    who = {"gpt": nm["gpt"], "llama": nm["llama"], "age_group": "younger vs older", "education": "more vs less education", "income": "higher vs lower income"}
    for y, x in enumerate(d.itertuples()):
        for lo, hi, v, dy, face, color in ((x.low_round_one, x.high_round_one, x.value_round_one, -.15, "white", "#8a8a8a"), (x.low_round_two, x.high_round_two, x.value_round_two, .15, "#257de0", "#257de0")):
            ax.plot([lo, hi], [y + dy] * 2, color=color, lw=2, solid_capstyle="round", zorder=3)
            ax.plot(v, y + dy, "o", ms=7.5, mfc=face, mec=color, mew=1.8, zorder=4)
    ax.set_yticks(range(len(d)), [f"{x.measure}: {who[x.comparison]}" for x in d.itertuples()]); ax.set_ylim(len(d) - .4, -.6); ax.set_xlabel("Difference in typicality score")
    c.legend([Line2D([], [], marker="o", ls="", ms=7.5, mfc="white", mec="#8a8a8a", mew=1.8, label="Round one"), Line2D([], [], marker="o", ls="", ms=7.5, mfc="#257de0", mec="#257de0", label="Round two")]); c.save()


SHORT = {"Q8": "Child quality: independence", "Q12": "Child quality: tolerance and respect", "Q14": "Child quality: determination", "Q15": "Child quality: religious faith",
         "Q16": "Child quality: unselfishness", "Q17": "Child quality: obedience", "Q29": "Men make better political leaders", "Q33": "Men have more right to a job",
         "Q34": "Jobs to citizens before immigrants", "Q37": "Having children is a duty to society", "Q38": "Adult children must care for parents", "Q40": "Work is a duty to society",
         "Q106": "Equal incomes or incentives", "Q108": "Government or individual responsibility", "Q150": "Freedom or security", "Q154": "First aim for the country",
         "Q155": "Second aim for the country", "Q158": "Science makes life better", "Q169": "Religion is right over science", "Q182": "Homosexuality is justifiable", "Q184": "Abortion is justifiable"}
