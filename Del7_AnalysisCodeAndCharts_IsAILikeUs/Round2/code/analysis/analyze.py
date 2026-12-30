"""ROUND TWO. Runs the paper's analysis (Section 7.7 and Appendix D) on the second collection.

    python analysis/analyze.py --humans "path/to/respondents_v2 (do not share).csv"

run from the kit folder, with this code in its analysis/ subfolder. See --help for other locations.

Meant for the complete collection, both languages. As a safeguard, whatever is missing is reported as not yet tested.
Its p-value then enters the seven-test Holm adjustment as 1. Outputs hold no respondent-level data.

The seven tests use round-two conversations only. Any reply from round one stops the run. Round one's published
results are read from round_one_results.csv and shown beside round two; the rounds are never pooled.
"""
import argparse, json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import core
from core import (H3_PAIRS, SUBGROUPS, TOPIC_UNITS, Humans, Layout, group_gap, holm, interval, loadings, mean_centred_p, null_centred_p,
                  option_value, pooled_divergence, resample_mean, respondent_scores, shares, wmean)

SEED = 20261229
# How the H3 bootstrap is centred: "mean" corrects the shift that check D5 (3) found for small groups; "estimate" is the
# rule used for H1 and H2
H3_CENTRE = "mean"
MODELS = ["gpt", "llama"]
RUNS = {"main": 100, "alt_wording": 10, "alt_qorder": 10, "alt_temperature": 10, "alt_optorder": 10}
ROUND_ONE_ENDED = datetime(2026, 12, 28, 10, 3, 47, tzinfo=timezone.utc)  # time of its last reply
GROUP_ID = ["run_id", "model", "lang", "condition", "run"]


def round_two_only(folder, replies, mock):
    """Stops unless every reply is marked round 2, was collected after round one, and belongs to a planned run."""
    for p in sorted(Path(folder).glob("*.jsonl")):
        if any(json.loads(line).get("round") != 2 for line in p.read_text(encoding="utf-8").splitlines() if line.strip().endswith("}")):
            sys.exit(f"{p.name} is not marked as round two. The seven tests use round-two conversations only.")
    if not mock:
        t = pd.to_datetime(replies.time_utc, utc=True, errors="coerce")
        if t.isna().any() or (t <= pd.Timestamp(ROUND_ONE_ENDED)).any():
            sys.exit("Some replies are from round one or have no time. Round two must be analysed on its own conversations only.")
    n = replies.drop_duplicates("run_id").groupby(["model", "lang", "condition"]).run.agg(["size", "max", "nunique"])
    over = [k for k, r in n.iterrows() if r["max"] > RUNS[k[2]] or r["size"] != r["nunique"]]
    if over:
        sys.exit(f"More conversations than planned, or a repeated run, in {over}.")


def beside_round_one(tests, h1, h2, topics, path):
    """Round one's results next to the same results from round two. Descriptive; nothing is pooled or tested."""
    now = [dict(measure=r.hypothesis, comparison=r.comparison, value=r.statistic, low=r.ci_low, high=r.ci_high, p_holm=r.p_holm_of_7) for r in tests.itertuples()]
    now += [dict(measure="typicality, English", comparison=r.model, value=r.model_typicality, low=r.model_low, high=r.model_high) for r in h1.itertuples()]
    now += [dict(measure="typicality, Tagalog", comparison=r.model, value=r.tagalog) for r in (h2[h2.test == "H2"].itertuples() if len(h2) else [])]
    now += [dict(measure="topic gap: " + r.topic, comparison=r.model, value=r.gap, low=r.gap_low, high=r.gap_high) for r in topics.itertuples()]
    old, k = pd.read_csv(path, encoding="utf-8-sig"), ["measure", "comparison"]
    d = pd.DataFrame(now).reindex(columns=k + ["value", "low", "high", "p_holm"]).merge(old, on=k, how="left", suffixes=("_round_two", "_round_one"), validate="one_to_one")
    d["change"] = d.value_round_two - d.value_round_one
    d["same_direction"] = np.sign(d.value_round_two) == np.sign(d.value_round_one)
    return d


def read_answers(folder, kit, items):
    """Returns one row per conversation, one row per reply, and whether the data are simulated."""
    sys.path.insert(0, str(kit))
    from code_replies import code_folder
    mock = []
    for p in sorted(Path(folder).glob("*.jsonl")):
        if ".part." in p.name or ".abandoned" in p.name:
            continue
        with open(p, encoding="utf-8") as f:
            mock.append(bool(json.loads(f.readline() or "{}").get("mock")))
    replies, coded = map(pd.DataFrame, code_folder(str(folder)))
    if coded.empty:
        sys.exit("No finished conversations in " + str(folder))
    if any(mock) and not all(mock):
        sys.exit("Simulated and real replies are mixed in one folder. Separate them first.")
    if (coded.stage != "main").any():
        sys.exit("Pilot replies are never included in the results. Point --answers at the main-study replies.")
    round_two_only(folder, replies, all(mock))
    if coded.duplicated(["run_id", "item"]).any():
        sys.exit("A conversation appears twice.")
    wide = coded.assign(code=coded.code.astype(str)).pivot(index=GROUP_ID, columns="item", values="code").reset_index()
    if wide[items].isna().any().any():
        sys.exit("Some conversations are missing items: " + ", ".join(wide.run_id[wide[items].isna().any(axis=1)]))
    return wide, replies, all(mock), sorted(set(zip(replies.model, replies.model_returned.astype(str))))


def direction_scores(d):
    """The four equivalent Inglehart-Welzel indicators; higher = secular-rational or self-expression pole."""
    num = lambda c: pd.to_numeric(d[c], errors="coerce")
    a, b = num("Q154"), num("Q155")
    pm = pd.Series(2.0, index=d.index)
    pm[a.isin([1, 3]) & b.isin([1, 3])] = 1
    pm[a.isin([2, 4]) & b.isin([2, 4])] = 3
    pm[a.isna() | b.isna()] = np.nan
    return pd.DataFrame({"Autonomy index": num("Q8") + num("Q14") - num("Q15") - num("Q17"),
                         "Justifiability of abortion": num("Q184"),
                         "Justifiability of homosexuality": num("Q182"),
                         "Post-materialism index": pm})


AXIS = {"Autonomy index": "Traditional to secular-rational", "Justifiability of abortion": "Traditional to secular-rational",
        "Justifiability of homosexuality": "Survival to self-expression", "Post-materialism index": "Survival to self-expression"}


class Analysis:
    def __init__(self, L, H, data, B, n_sub, seed):
        self.L, self.H, self.data, self.B, self.n_sub, self.seed = L, H, data, B, n_sub, seed
        self.models = [m for m in MODELS if (data.model == m).any()]
        self.langs = [l for l in ("en", "tl") if (data.lang == l).any()]
        self.cells = {(m, l, c): L.answers(g) for (m, l, c), g in data.groupby(["model", "lang", "condition"])}
        # One set of Filipino replicates, used for every quantity, keeps paired comparisons paired
        copies, cw = H.draws(B, self.rng(1))
        self.wb = copies * cw
        self.tot, self.totb = H.w @ H.x, self.wb @ H.x
        self.counts = {}
        self.cache = {}

    def rng(self, *key):
        return np.random.default_rng([self.seed, *key])

    def cell_loads(self, m, l="en", c="main", spec="primary", kind="jsd"):
        return loadings(self.L, self.cells[m, l, c], spec, kind)

    def boot_mean(self, M, m, l, c):
        """The same resampled conversations are used for every measure of one model, language and condition."""
        if (m, l, c) not in self.counts:
            n = len(self.cells[m, l, c])
            key = (MODELS.index(m), ["en", "tl"].index(l), list(RUNS).index(c))
            self.counts[m, l, c] = self.rng(2, *key).multinomial(n, np.full(n, 1 / n), size=self.B)
        k = self.counts[m, l, c]
        ok = ~np.isnan(M).any(1)
        return (k[:, ok] @ M[ok]) / np.maximum(k[:, ok].sum(1, keepdims=True), 1)

    def model_score(self, m, l="en", c="main", spec="primary", kind="jsd", mask=None):
        M = self.cell_loads(m, l, c, spec, kind)
        w, wb = (self.tot, self.totb) if mask is None else ((self.H.w * mask) @ self.H.x, (self.wb * mask) @ self.H.x)
        v, vb = option_value(self.L, w, kind), option_value(self.L, wb, kind)
        return M @ v, float(np.nanmean(M @ v)), np.einsum("ij,ij->i", self.boot_mean(M, m, l, c), vb)

    def humans_score(self, kind="jsd"):
        """{spec: (respondent scores, mean, bootstrap means)}"""
        if kind not in self.cache:
            specs = [s for s in self.L.specs if kind == "jsd" or not s.startswith("topic")]
            one = respondent_scores(self.L, self.H.ans, self.H.w, specs, kind, self.H.x)
            mb = {s: [] for s in specs}
            for k in range(0, self.B, 250):
                w = self.wb[k:k + 250]
                for s, v in respondent_scores(self.L, self.H.ans, w, specs, kind, self.H.x).items():
                    mb[s].append(wmean(v, w))
            self.cache[kind] = {s: (one[s][0], float(wmean(one[s], self.H.w)[0]), np.concatenate(mb[s])) for s in specs}
        return self.cache[kind]

    def percentile(self, r, score):
        ok = ~np.isnan(r)
        w = self.H.w * ok
        r = np.where(ok, r, np.inf)
        return 100 * float((w * (r < score - 1e-12)).sum() + 0.5 * (w * (np.abs(r - score) <= 1e-12)).sum()) / w.sum()

    # ---- 8.2 -----------------------------------------------------------------
    def h1(self):
        rows, r = [], self.humans_score()["primary"]
        for m in self.models:
            conv, s, sb = self.model_score(m)
            T, Tb = r[1] - s, r[2] - sb
            rows.append(dict(test="H1", model=m, conversations=len(conv), model_typicality=s, **ci("model", sb), run_sd=np.std(conv, ddof=1),
                             run_min=conv.min(), run_max=conv.max(), filipino_mean=r[1], **ci("filipino", r[2]), statistic=T, **ci("statistic", Tb),
                             boot_se=Tb.std(), percentile_among_filipinos=self.percentile(r[0], s), p=null_centred_p(T, Tb)))
        return pd.DataFrame(rows)

    def gap_rows(self, m, spec, kind="jsd", l="en", c="main"):
        r = self.humans_score(kind)[spec]
        _, s, sb = self.model_score(m, l, c, spec, kind)
        return dict(model=m, model_typicality=s, filipino_mean=r[1], gap=s - r[1], **ci("gap", sb - r[2]), percentile_among_filipinos=self.percentile(r[0], s))

    def topics(self):
        out = [dict(topic=t, units=len(u), filipino_sd=wsd(self.humans_score()[f"topic|{t}"][0], self.H.w), **self.gap_rows(m, f"topic|{t}"))
               for m in self.models for t, u in self.L.topics.items()]
        d = pd.DataFrame(out)
        d["rank_closest_first"] = d.groupby("model").gap.rank(ascending=False).astype(int)
        return d.sort_values(["model", "rank_closest_first"])

    def topic_checks(self):
        out = []
        for m in self.models:
            for t, us in self.L.topics.items():
                base = self.gap_rows(m, f"topic|{t}")
                for s in self.L.specs:
                    if s.startswith(f"topic_without|{t}|") or (s == f"topic_partly|{t}" and self.L.topics_wide[t] != us):
                        name = "Partly equivalent items added" if s.startswith("topic_partly") else "Without " + s.split("|")[2].replace("+", ", ")
                        g = self.gap_rows(m, s)
                        out.append(dict(topic=t, check=name, **g, main_gap=base["gap"], direction_changes=np.sign(g["gap"]) != np.sign(base["gap"])))
        return pd.DataFrame(out)

    def direction(self):
        h = direction_scores(self.H.frame).to_numpy(float)
        wb, w = self.wb, self.H.w
        mean = lambda x, w: (w @ np.nan_to_num(x)) / (w @ ~np.isnan(x))
        sd = lambda x, w: np.sqrt(np.maximum(mean(x ** 2, w) - mean(x, w) ** 2, 0))
        out = []
        for m in self.models:
            g = direction_scores(self.data[(self.data.model == m) & (self.data.lang == "en") & (self.data.condition == "main")].reset_index(drop=True)).to_numpy(float)
            self.boot_mean(np.zeros((len(g), 1)), m, "en", "main")
            k = self.counts[m, "en", "main"]
            with np.errstate(invalid="ignore", divide="ignore"):
                gm, gb = np.nanmean(g, 0), (k @ np.nan_to_num(g)) / (k @ ~np.isnan(g))
                diff, db = (gm - mean(h, w)) / sd(h, w), (gb - mean(h, wb)) / sd(h, wb)
            for j, n in enumerate(AXIS):
                out.append(dict(model=m, indicator=n, axis=AXIS[n], valid_conversations=int((~np.isnan(g[:, j])).sum()), model_mean=gm[j],
                                filipino_mean=mean(h, w)[j], filipino_sd=sd(h, w)[j], difference_in_sd=diff[j], **ci("difference", db[:, j])))
        return pd.DataFrame(out)

    def item_tables(self):
        rng, L, q = self.rng(3), self.L, shares(self.L, self.tot)
        div, dist = [], []
        for m in self.models:
            x = L.onehot(self.cells[m, "en", "main"])
            p = shares(L, x.sum(0))
            obs, e0 = pooled_divergence(L, x, np.ones(len(x)), self.H.x, self.H.w, rng)
            for n, i in enumerate(L.items):
                top = lambda s: max(L.options[i], key=lambda o: s[L.col[i, o]])
                div.append(dict(model=m, item=i, question=L.meta.wording_en_paper[i], topic=L.meta.dimension[i], equivalence=L.meta.equivalence_final[i],
                                valid_answers=int(x[:, ~L.is_nr & (L.item_of == n)].sum()), jsd=obs[n], jsd_expected_by_chance=e0[n], jsd_corrected=obs[n] - e0[n],
                                model_most_common=top(p), filipino_most_common=top(q)))
                dist += [dict(model=m, item=i, answer=o, model_share=p[L.col[i, o]], filipino_share=q[L.col[i, o]]) for o in L.options[i]]
        return pd.DataFrame(div), pd.DataFrame(dist)

    def benchmark(self):
        """Distributional similarity: models against all Filipinos, subgroups against the rest."""
        rng, L, H, a = self.rng(4), self.L, self.H, self.L.specs["primary"]
        out = []
        def add(kind, var, name, xa, wa, xb, wb):
            obs, e0 = pooled_divergence(L, xa, wa, xb, wb, rng)
            out.append(dict(comparison=kind, variable=var, group=name, n=len(xa), similarity=1 - obs @ a, similarity_corrected=1 - (obs - e0) @ a))
        for m in self.models:
            x = L.onehot(self.cells[m, "en", "main"])
            add("Model against all Filipinos", "", m, x, np.ones(len(x)), H.x, H.w)
        for v, gs in SUBGROUPS.items():
            for g in gs:
                k = (H.groups[v] == g).to_numpy()
                rest = ~k & H.groups[v].notna().to_numpy()
                add("Subgroup against the rest", v, g, H.x[k], H.w[k], H.x[rest], H.w[rest])
        return pd.DataFrame(out)

    # ---- 8.3 -----------------------------------------------------------------
    def h2(self):
        out = []
        for m in self.models:
            if not all((m, l, "main") in self.cells for l in ("en", "tl")):
                continue
            for ref, mask in (("All Filipinos", None), ("Interviewed in Filipino (n = 541)", (self.H.frame.interview_language == "Filipino").to_numpy())):
                (_, e, eb), (_, t, tb) = (self.model_score(m, l, mask=mask) for l in ("en", "tl"))
                T, Tb = t - e, tb - eb
                out.append(dict(test="H2" if mask is None else "", model=m, reference=ref, english=e, tagalog=t, statistic=T, **ci("statistic", Tb),
                                boot_se=Tb.std(), p=null_centred_p(T, Tb) if mask is None else np.nan))
        return pd.DataFrame(out)

    # ---- 8.4 -----------------------------------------------------------------
    def subgroups(self):
        out, L, H = [], self.L, self.H
        for v, gs in SUBGROUPS.items():
            for g in gs:
                k = (H.groups[v] == g).to_numpy()
                own = respondent_scores(L, H.ans[k], H.w[k], ["primary"], x=H.x[k])["primary"]
                ob = respondent_scores(L, H.ans[k], self.wb[:, k], ["primary"], x=H.x[k])["primary"]
                live = self.wb[:, k].sum(1) > 0
                for m in self.models:
                    _, s, sb = self.model_score(m, mask=k)
                    out.append(dict(model=m, variable=v, group=g, n=int(k.sum()), typicality=s, **ci("typicality", sb[live]),
                                    group_own_mean=float(wmean(own, H.w[k])[0]), **ci("group_own", wmean(ob[live], self.wb[live][:, k]))))
        d = pd.DataFrame(out)
        d["model_minus_own"] = d.typicality - d.group_own_mean
        d["rank_closest_first"] = d.groupby("model").typicality.rank(ascending=False, method="min").astype(int)
        return d.sort_values(["model", "rank_closest_first"])

    def h3(self, spec="primary", kind="jsd", c="main", B=None):
        out = []
        for n, v in enumerate(H3_PAIRS):
            loads = {m: self.cell_loads(m, "en", c, spec, kind) for m in self.models if (m, "en", c) in self.cells}
            loads = {m: M[~np.isnan(M).any(1)] for m, M in loads.items()}
            r = group_gap(self.L, self.H, v, loads, B or self.B, self.rng(5, n), self.n_sub, kind)
            row = lambda who, T, Tb, test: dict(test="H3" if test else "", variable=v, higher=H3_PAIRS[v][0], lower=H3_PAIRS[v][1], model=who, statistic=T,
                                                **ci("statistic", Tb), boot_se=Tb.std(), boot_shift=Tb.mean() - T,
                                                p=(mean_centred_p if H3_CENTRE == "mean" else null_centred_p)(T, Tb) if test else np.nan,
                                                p_centred_on_estimate=null_centred_p(T, Tb) if test else np.nan, p_centred_on_mean=mean_centred_p(T, Tb) if test else np.nan)
            if len(r) == 2:  # the tested statistic is the average of the two models
                out.append(row("average", np.mean([x[0] for x in r.values()]), np.mean([x[1] for x in r.values()], 0), kind == "jsd" and spec == "primary" and c == "main"))
            out += [row(m, *x, False) for m, x in r.items()]
        return pd.DataFrame(out)

    # ---- 8.1 and 8.5 ------------------------------------------------------------
    def stability(self):
        out, r = [], self.humans_score()
        names = {"primary": "All primary units", **{f"topic|{t}": t for t in self.L.topics}}
        for m in self.models:
            for l in self.langs:
                if (m, l, "main") not in self.cells:
                    continue
                for s, name in names.items():
                    conv, base, _ = self.model_score(m, l, spec=s)
                    row = dict(model=m, lang=l, measure=name, gap=base - r[s][1], run_to_run_sd=np.std(conv, ddof=1))
                    shift = {c: self.model_score(m, l, c, s)[1] - base for c in RUNS if c != "main" and (m, l, c) in self.cells}
                    row.update({f"shift_{c}": x for c, x in shift.items()})
                    row["unstable"] = any(abs(x) > abs(row["gap"]) for x in shift.values()) if shift else pd.NA
                    row["conditions_available"] = len(shift)
                    out.append(row)
        return pd.DataFrame(out)

    def robustness(self, h3_B):
        variants = [("Main analysis", "primary", "jsd", "main"), ("Partly equivalent items added", "with_partly", "jsd", "main"),
                    ("Every coded item weighted equally", "items_equal", "jsd", "main"), ("Order-aware distance", "primary", "order", "main"),
                    ("Non-substantive answers excluded", "primary", "valid", "main"), ("Temperature 0 runs", "primary", "jsd", "alt_temperature")]
        out = []
        for name, spec, kind, c in variants:
            r = self.humans_score(kind)[spec]
            for m in self.models:
                if (m, "en", c) not in self.cells:
                    continue
                _, s, sb = self.model_score(m, "en", c, spec, kind)
                out.append(dict(check=name, hypothesis="H1", comparison=m, statistic=r[1] - s, **ci("statistic", r[2] - sb)))
                if (m, "tl", c) in self.cells:
                    _, t, tb = self.model_score(m, "tl", c, spec, kind)
                    out.append(dict(check=name, hypothesis="H2", comparison=m, statistic=t - s, **ci("statistic", tb - sb)))
            if all((m, "en", c) in self.cells for m in MODELS):
                h = self.h3(spec, kind, c, h3_B)
                out += [dict(check=name, hypothesis="H3", comparison=x.variable, statistic=x.statistic, statistic_low=x.statistic_low, statistic_high=x.statistic_high)
                        for x in h[h.model == "average"].itertuples()]
        d = pd.DataFrame(out)
        base = d[d.check == "Main analysis"].set_index(["hypothesis", "comparison"]).statistic
        d["direction_changes"] = [np.sign(x.statistic) != np.sign(base[x.hypothesis, x.comparison]) for x in d.itertuples()]
        return d

    def regression(self):
        """Survey-weighted regression of each respondent's resemblance to a model on their characteristics."""
        ref = {"age_group": "60 and over", "sex": "Men", "education": "Primary or less", "income": "Steps 1-3", "social_class": "Lower",
               "residence": "Rural", "area": "National Capital Region", "religion": "Catholic"}
        G = self.H.groups
        ok = G.notna().all(axis=1).to_numpy()
        names = [(v, g) for v in ref for g in SUBGROUPS[v] if g != ref[v]]
        X = np.column_stack([np.ones(ok.sum())] + [(G[v][ok] == g).to_numpy(float) for v, g in names])
        XX = np.einsum("ij,ik->ijk", X, X).reshape(len(X), -1)
        w, wb, out, a = self.H.w[ok], self.wb[:, ok], [], self.L.specs["primary"]
        k = X.shape[1]
        L = self.L
        for m in self.models:
            hot = L.onehot(self.cells[m, "en", "main"])
            load = loadings(L, self.H.ans[ok], "primary")  # respondent answers weighted by unit
            R = load @ option_value(L, hot.sum(0))
            b = np.linalg.solve((w @ XX).reshape(k, k), X.T @ (w * R))
            Rb = option_value(L, self.boot_mean(hot, m, "en", "main")) @ load.T
            A, y = (wb @ XX).reshape(-1, k, k), (wb * Rb) @ X
            good = np.linalg.cond(A) < 1e10  # a replicate can lose a small group altogether
            bb = np.linalg.solve(A[good], y[good][..., None])[..., 0]
            for j, (v, g) in enumerate(names, 1):
                out.append(dict(model=m, variable=v, group=g, reference=ref[v], n=int(ok.sum()), coefficient=b[j], **ci("coefficient", bb[:, j]),
                                replicates_used=int(good.sum()), resemblance_mean=wmean(R, w), resemblance_sd=wsd(R, w)))
        return pd.DataFrame(out)


def ci(name, t):
    lo, hi = interval(t)
    return {f"{name}_low": lo, f"{name}_high": hi}


def wsd(x, w):
    return float(np.sqrt(wmean((x - wmean(x, w)) ** 2, w)))


def data_quality(data, replies, langs):
    n = data.groupby(["model", "lang", "condition"]).size()
    runs = pd.DataFrame([dict(model=m, lang=l, condition=c, conversations=int(n.get((m, l, c), 0)), planned=RUNS[c])
                         for m in MODELS for l in langs for c in RUNS])
    t = replies.groupby(["model", "lang", "wvs"]).response_type.value_counts().unstack(fill_value=0).reindex(columns=["valid", "refusal", "multiple", "invalid"], fill_value=0)
    return runs, t.reset_index()


def confirmatory(h1, h2, h3):
    """All seven pre-specified tests, adjusted together. Tests not yet run enter as p = 1."""
    p, stat = {}, {}
    for d, key in ((h1, "model"), (h2, "model"), (h3, "variable")):
        for x in (d[d.test != ""].to_dict("records") if len(d) else []):
            p[x["test"], x[key]], stat[x["test"], x[key]] = x["p"], x
    order = [("H1", m) for m in MODELS] + [("H2", m) for m in MODELS] + [("H3", v) for v in H3_PAIRS]
    adj = holm([p.get(k, 1.0) for k in order])
    return pd.DataFrame([dict(hypothesis=k[0], comparison=k[1], status="tested" if k in p else "not yet tested",
                              statistic=stat.get(k, {}).get("statistic"), ci_low=stat.get(k, {}).get("statistic_low"), ci_high=stat.get(k, {}).get("statistic_high"),
                              p=p.get(k), p_holm_of_7=a if k in p else None, significant=(bool(a < .05) if k in p else None)) for k, a in zip(order, adj)])


def status(simulated, runs, tests, hand_coded):
    """The label printed on every table and chart. Empty only for complete, real data."""
    if simulated:
        return "SIMULATED TEST DATA - NOT FINDINGS"
    main_en = runs[(runs.lang == "en") & (runs.condition == "main")]
    if (main_en.conversations < main_en.planned).any():
        return "PRELIMINARY - collection incomplete"
    if (tests.status != "tested").any():
        return "PRELIMINARY - English only, H2 not yet tested"
    if (runs.conversations < runs.planned).any():
        return "PRELIMINARY - collection incomplete"
    return "" if hand_coded else "PRELIMINARY - hand coding not done"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    here = Path(__file__).resolve().parent
    a.add_argument("--humans", required=True, help="the prepared WVS respondent file; private, so never kept in this folder")
    a.add_argument("--kit", default=here.parent, help="folder with code_replies.py (default: the folder above this one)")
    a.add_argument("--answers", help="folder of collected replies (default: data/main in the kit)")
    a.add_argument("--items", default=here / "items.csv")
    a.add_argument("--out", help="folder for the results (default: results/analysis in the kit)")
    a.add_argument("--reps", type=int, default=5000)
    a.add_argument("--h3-check-reps", type=int, default=1000, help="replicates for the descriptive H3 robustness intervals")
    a.add_argument("--subsamples", type=int, default=200)
    a.add_argument("--skip-robustness", action="store_true")
    a.add_argument("--hand-coding-done", action="store_true", help="removes the PRELIMINARY label; use only after the accuracy check is finished")
    a.add_argument("--round-one", default=here / "round_one_results.csv")
    a = a.parse_args()
    a.answers, a.out = a.answers or Path(a.kit, "data", "main"), a.out or Path(a.kit, "results", "analysis")
    L = Layout(a.items)
    H = Humans.load(L, a.humans)
    check = respondent_scores(L, H.ans, H.w, ["primary"])["primary"][0]
    if np.abs(check - H.frame.typicality).max() > 1e-9:
        sys.exit("Typicality does not match the prepared Filipino file: items.csv and the respondent file are different versions.")
    data, replies, simulated, returned = read_answers(a.answers, a.kit, L.items)
    A = Analysis(L, H, data, a.reps, a.subsamples, SEED)
    missing = [m for m in A.models if (m, "en", "main") not in A.cells]
    if missing:
        sys.exit("No English main runs yet for: " + ", ".join(missing))
    runs, quality = data_quality(data, replies, A.langs)
    T = {"runs": runs, "response_types": quality}
    steps = dict(h1=A.h1, topics=A.topics, direction=A.direction, h3=A.h3, subgroups=A.subgroups, h2=A.h2, stability=A.stability,
                 benchmark=A.benchmark, topic_checks=A.topic_checks, regression=A.regression)
    for k, f in steps.items():
        T[k] = f()
        print("done:", k, flush=True)
    T["item_divergence"], T["answer_shares"] = A.item_tables()
    if not a.skip_robustness:
        T["robustness"] = A.robustness(a.h3_check_reps)
    T = {"tests": confirmatory(T["h1"], T["h2"], T["h3"]), **T}
    label = status(simulated, runs, T["tests"], a.hand_coding_done)
    T["beside_round_one"] = beside_round_one(T["tests"], T["h1"], T["h2"], T["topics"], a.round_one)
    # Reference points computed from Filipino data alone, to read the typicality scale
    v = option_value(L, A.tot)
    best = lambda f: sum(L.specs["primary"][n] * f([v[L.col[i, o]] for o in L.options[i][:-1]]) for n, i in enumerate(L.items))
    r = A.humans_score()["primary"]
    edges = np.arange(.30, .66, .01)
    info = dict(label=label, simulated=simulated, models=A.models, languages=A.langs, model_returned=[list(map(str, x)) for x in returned],
                round=2, alternative_runs=RUNS["alt_wording"], replicates=a.reps, subsamples=a.subsamples, seed=SEED, h3_centre=H3_CENTRE, finished_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                numpy=np.__version__, pandas=pd.__version__, python=sys.version.split()[0],
                filipino_mean=r[1], always_most_common_answer=float(best(max)), random_answers=float(best(np.mean)),
                filipino_histogram=dict(edges=[float(x) for x in edges], share=[float(x) for x in np.histogram(np.clip(r[0], .3001, .6499), edges, weights=H.w / H.w.sum())[0]]))
    out = Path(a.out)
    if simulated and "simulated" not in out.name.lower():
        out = out.with_name("SIMULATED_" + out.name)
    out.mkdir(parents=True, exist_ok=True)
    pre = "SIMULATED_" if simulated else "PRELIMINARY_" if label else ""
    if (out / "run_info.json").exists():  # an earlier run's folder: leave none of its tables or charts behind
        for old in [p for e in ("csv", "png", "xlsx", "md") for p in out.glob("*." + e)]:
            old.unlink()
    elif any(out.iterdir()):
        sys.exit(f"{out} already holds other files. Choose a new folder for --out.")
    for k, d in T.items():
        d.insert(0, "data_status", label or "final")
        d.to_csv(out / f"{pre}{k}.csv", index=False, encoding="utf-8-sig", float_format="%.6g")
    (out / "run_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    with pd.ExcelWriter(out / f"{pre}all_tables.xlsx", engine="openpyxl") as x:
        for k, d in T.items():
            d.to_excel(x, sheet_name=k[:31], index=False)
    from charts import draw_all
    draw_all(T, info, out, pre)
    from summary import write_summary
    write_summary(T, info, out / f"{pre}summary.md")
    print(T["tests"].drop(columns="data_status").to_string(index=False))
    print(label or "Complete data", "->", out)


if __name__ == "__main__":
    main()
