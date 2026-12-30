"""Measures, bootstrap and tests for the paper's Sections 7.1, 7.6, 7.7 and Appendix D.

Every score is built from one table: rows are answer sets (a respondent or a conversation) and
columns are item-by-option indicators. Non-substantive answers (NR) are an option of their own.
"""
import copy
import numpy as np
import pandas as pd

NR = "NR"
CHILD = ["Q8", "Q12", "Q14", "Q15", "Q16", "Q17"]
# Topic -> candidate scoring units (Section 7.1); which items count comes from items.csv
TOPIC_UNITS = {
    "Self versus community": [["Q8", "Q14", "Q15", "Q17"], ["Q37"], ["Q40"], ["Q108"]],
    "Authority and tradition": [["Q45"], ["Q69"], ["Q169"], ["Q184"]],
    "Care and reciprocity": [["Q12", "Q16"], ["Q38"], ["Q57"]],
    "Fairness and equality": [["Q29"], ["Q33"], ["Q34"], ["Q106"], ["Q182"]],
    "Openness to change versus security": [["Q42"], ["Q150"], ["Q154", "Q155"], ["Q158"]],
}
# Items whose options have no order, or only two options; they keep the JSD in the order-aware version
UNORDERED = set(CHILD) | {"Q42", "Q57", "Q150", "Q154", "Q155"}
SUBGROUPS = {
    "sex": ["Women", "Men"],
    "age_group": ["18-29", "30-44", "45-59", "60 and over"],
    "education": ["Primary or less", "Secondary", "Post-secondary or tertiary"],
    "income": ["Steps 1-3", "Steps 4-7", "Steps 8-10"],
    "social_class": ["Upper or upper middle", "Lower middle", "Working", "Lower"],
    "residence": ["Urban", "Rural"],
    "area": ["National Capital Region", "Balance Luzon", "Visayas", "Mindanao"],
    "religion": ["Catholic", "Other Christian", "Muslim", "Other religion or none"],
}
# H3: (higher category, lower category)
H3_PAIRS = {"age_group": ("18-29", "60 and over"),
            "education": ("Post-secondary or tertiary", "Primary or less"),
            "income": ("Steps 8-10", "Steps 1-3")}


class Layout:
    """Column layout, scoring units and weights, read from items.csv."""
    def __init__(self, items_csv):
        m = pd.read_csv(items_csv, encoding="utf-8-sig").set_index("item_code")
        self.meta, self.items = m, list(m.index)
        self.options = {i: [str(k) for k in range(int(m.scale_min[i]), int(m.scale_max[i]) + 1)] + [NR] for i in self.items}
        self.col = {(i, o): n for n, (i, o) in enumerate((i, o) for i in self.items for o in self.options[i])}
        self.n = len(self.col)
        self.start = np.array([self.col[i, self.options[i][0]] for i in self.items])
        self.item_of = np.array([self.items.index(i) for (i, _) in self.col])
        self.is_nr = np.array([o == NR for (_, o) in self.col])
        eq = [i for i in self.items if m.in_primary[i] == "yes"]
        wide = [i for i in self.items if m.in_partly_equivalent_sensitivity[i] == "yes"]
        self.equivalent, self.wide = eq, wide
        self.primary_units, self.wide_units = self._units(eq), self._units(wide)
        self.topics = {t: [k for u in us if (k := [i for i in u if i in eq])] for t, us in TOPIC_UNITS.items()}
        self.topics_wide = {t: [k for u in us if (k := [i for i in u if i in wide])] for t, us in TOPIC_UNITS.items()}
        # Each specification is a vector of item weights that sums to 1
        self.specs = {"primary": self._weights(self.primary_units),
                      "with_partly": self._weights(self.wide_units),
                      "items_equal": self._weights([[i] for i in eq])}
        for t, us in self.topics.items():
            self.specs[f"topic|{t}"] = self._weights(us)
            self.specs[f"topic_partly|{t}"] = self._weights(self.topics_wide[t])
            for u in us:
                if len(us) > 1:
                    self.specs[f"topic_without|{t}|{'+'.join(u)}"] = self._weights([x for x in us if x != u])
        self.dist = np.zeros((self.n, self.n))  # |j - k| / (K - 1) inside each ordered item
        for i in self.items:
            if i not in UNORDERED:
                c = [self.col[i, o] for o in self.options[i][:-1]]
                k = np.arange(len(c))
                self.dist[np.ix_(c, c)] = np.abs(k[:, None] - k) / (len(c) - 1)
        self.ordered = np.array([i not in UNORDERED for i in self.items])

    def only(self, used):
        """The same layout cut down to the given item numbers, and the columns it keeps (for speed)."""
        S, c = copy.copy(self), np.flatnonzero(np.isin(self.item_of, used))
        S.n, S.is_nr, S.dist, S.ordered = len(c), self.is_nr[c], self.dist[np.ix_(c, c)].astype(np.float32), self.ordered[used]
        S.item_of = np.searchsorted(used, self.item_of[c])
        S.start = np.searchsorted(c, self.start[used])
        return S, c

    @staticmethod
    def _units(keep):
        return [u for u in [[i for i in CHILD if i in keep]] + [[i] for i in keep if i not in CHILD] if u]

    def _weights(self, units):
        w = np.zeros(len(self.items))
        for u in units:
            for i in u:
                w[self.items.index(i)] = 1 / (len(units) * len(u))
        return w

    def answers(self, frame):
        """Column number of each answer: rows x items."""
        out = np.empty((len(frame), len(self.items)), int)
        for n, i in enumerate(self.items):
            c = frame[i].astype(str).map({o: self.col[i, o] for o in self.options[i]})
            if c.isna().any():
                raise ValueError(f"{i}: codes outside the questionnaire: {sorted(set(frame[i][c.isna()].astype(str)))}")
            out[:, n] = c
        return out

    def onehot(self, ans):
        x = np.zeros((len(ans), self.n))
        np.put_along_axis(x, ans, 1, 1)
        return x


def closeness(q):
    """1 - JSD between 'all weight on one option' and a distribution giving that option share q (D1)."""
    q = np.asarray(q)
    return 0.5 * ((1 + q) * np.log2(1 + q) - q * np.log2(np.where(q > 0, q, 1)))


def per_item_sum(L, a):
    return np.add.reduceat(a, L.start, axis=-1)


def shares(L, totals, valid_only=False):
    """Weighted option totals (..., columns) -> shares within each item."""
    t = np.where(L.is_nr, 0, totals) if valid_only else totals
    s = per_item_sum(L, t)[..., L.item_of]
    return np.divide(t, s, out=np.zeros(t.shape, np.result_type(t, np.float32)), where=s > 0)


def option_value(L, q_or_totals, kind="jsd"):
    """How typical each option is of a group, given the group's weighted totals.
    kind: jsd (primary), valid (NR left out), order (Wasserstein-1 for ordered items)."""
    q = shares(L, q_or_totals, kind != "jsd")
    v = closeness(q)
    if kind == "order":
        v = np.where(L.ordered[L.item_of], 1 - q @ L.dist, v)
    return np.where(L.is_nr, 0, v) if kind != "jsd" else v


def loadings(L, ans, spec, kind="jsd"):
    """Rows x columns matrix such that loadings @ option_value = typicality of each row."""
    a = np.broadcast_to(L.specs[spec], ans.shape).copy()
    if kind != "jsd":  # a unit answered NR is left out and the others keep equal weight
        a[L.is_nr[ans]] = 0
        s = a.sum(1, keepdims=True)
        a = np.divide(a, s, out=np.full_like(a, np.nan), where=s > 0)
    x = np.zeros((len(ans), L.n))
    np.put_along_axis(x, ans, a, 1)
    return x


def respondent_scores(L, ans, w, specs, kind="jsd", x=None):
    """Typicality of each respondent against all others. w: (replicates, n). Returns {spec: (replicates, n)}."""
    w = np.atleast_2d(w)
    x = L.onehot(ans) if x is None else x
    tot = w @ x
    if kind != "jsd":
        tot = np.where(L.is_nr, 0, tot)
    item_tot = per_item_sum(L, tot)
    used = np.flatnonzero(sum(L.specs[s] for s in specs) > 0)
    num = {s: np.zeros(w.shape) for s in specs}
    den = {s: np.zeros(ans.shape[0]) for s in specs}
    for i in used:
        c = ans[:, i]
        ok = np.ones(len(c), bool) if kind == "jsd" else ~L.is_nr[c]
        d = item_tot[:, [i]] - w * ok
        d = np.where(d > 0, d, 1)
        if kind == "order" and L.ordered[i]:
            v = 1 - (tot @ L.dist)[:, c] / d
        else:
            v = closeness(np.clip((tot[:, c] - w) / d, 0, 1))
        for s in specs:
            a = L.specs[s][i]
            if a:
                num[s] += a * np.where(ok, v, 0)
                den[s] += a * ok
    return {s: num[s] / np.where(den[s] > 0, den[s], np.nan) for s in specs}


def wmean(x, w):
    return np.nansum(x * w, -1) / np.sum(np.where(np.isnan(x), 0, w), -1)


class Humans:
    def __init__(self, L, ans, weight, strata, fsu, groups):
        self.L, self.ans, self.w = L, ans, np.asarray(weight, float)
        self.x = L.onehot(ans)
        self.groups = groups
        self.fsu_code, names = pd.factorize(pd.Series(fsu))
        self.strata = pd.Series(np.asarray(strata)).groupby(self.fsu_code).first().to_numpy()
        self.n_fsu = len(names)

    @classmethod
    def load(cls, L, path):
        d = pd.read_csv(path, dtype={i: str for i in L.items}, keep_default_na=True)
        d[L.items] = d[L.items].fillna(NR)
        h = cls(L, L.answers(d), d.weight, d.area, d.first_stage_unit, d[list(SUBGROUPS)])
        h.frame = d
        return h

    def draws(self, B, rng):
        """Rao-Wu: in each stratum draw n - 1 of n first-stage units with replacement.
        Returns copies per respondent and the weight carried by each copy."""
        t = np.zeros((B, self.n_fsu), dtype=int)
        scale = np.zeros(self.n_fsu)
        for h in np.unique(self.strata):
            u = np.flatnonzero(self.strata == h)
            t[:, u] = rng.multinomial(len(u) - 1, np.full(len(u), 1 / len(u)), size=B)
            scale[u] = len(u) / (len(u) - 1)
        return t[:, self.fsu_code], self.w * scale[self.fsu_code]


def resample_mean(M, B, rng):
    """Mean loading over conversations, resampled as whole conversations: (B, columns)."""
    n = len(M)
    counts = rng.multinomial(n, np.full(n, 1 / n), size=B)
    return counts @ M / n


def interval(t):
    return np.nanpercentile(t, [2.5, 97.5], axis=0)


def null_centred_p(T, Tb):
    """One-sided p with the bootstrap distribution shifted to zero (Hall & Wilson, 1991; D2)."""
    return (1 + np.sum(Tb - T >= T)) / (len(Tb) + 1)


def mean_centred_p(T, Tb):
    """The same test with the bootstrap distribution centred on its own mean. It differs from the version above
    when resampling itself shifts the statistic, as it does when a small group is compared (H3, income)."""
    return (1 + np.sum(Tb - Tb.mean() >= T)) / (len(Tb) + 1)


def holm(p):
    """Holm-adjusted p-values. A test not yet run is entered as 1, the least favourable value.
    Adjusted values can only fall when a missing p-value is later replaced by a real one, so a result
    significant at this stage stays significant whatever the missing tests show."""
    p = np.asarray(p, float)
    o = np.argsort(p, kind="stable")
    adj = np.minimum(1, np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o]))
    out = np.empty(len(p))
    out[o] = adj
    return out


def matched_values(L, x, copy_w, hi, lo, n_sub, rng, kind="jsd"):
    """Mean option value for the higher and lower group, with the larger one cut to the smaller one's size.
    hi, lo: respondent index of every copy in the group. Returns (value_hi, value_lo)."""
    out = {}
    n = min(len(hi), len(lo))
    for name, g in (("hi", hi), ("lo", lo)):
        if len(g) == n:
            out[name] = option_value(L, copy_w[g] @ x[g], kind)
        else:
            pick = np.argpartition(rng.random((n_sub, len(g)), dtype=np.float32), n - 1, axis=1)[:, :n]
            m = np.zeros((n_sub, len(g)), dtype=x.dtype)
            np.put_along_axis(m, pick, 1, 1)
            out[name] = option_value(L, (m * copy_w[g]) @ x[g], kind).mean(0)
    return out["hi"], out["lo"]


def group_gap(L, H, var, loads, B, rng, n_sub=200, kind="jsd", labels=None, pair=None):
    """H3 statistic per model, with paired bootstrap replicates. loads: {model: loading matrix}.
    In a replicate each drawn unit's respondents enter once per draw, so both groups' sizes, and which
    of the two is larger, are recomputed. Returns {model: (T, Tb)}."""
    lab = np.asarray(H.groups[var] if labels is None else labels)
    a, b = pair or H3_PAIRS[var]
    models = list(loads)
    L, cols = L.only(np.unique(L.item_of[sum(np.abs(M).sum(0) for M in loads.values()) > 0]))  # items the score uses
    x, loads = H.x[:, cols].astype(np.float32), {m: M[:, cols] for m, M in loads.items()}
    hi, lo = np.flatnonzero(lab == a), np.flatnonzero(lab == b)
    vh, vl = matched_values(L, x, H.w.astype(np.float32), hi, lo, n_sub, rng, kind)
    T = {m: float(loads[m].mean(0) @ (vh - vl)) for m in models}
    copies, cw = H.draws(B, rng)
    cw = cw.astype(np.float32)
    boot = {m: resample_mean(loads[m], B, rng) for m in models}
    Tb = {m: np.empty(B) for m in models}
    for r in range(B):
        t = copies[r]
        vh, vl = matched_values(L, x, cw, np.repeat(hi, t[hi]), np.repeat(lo, t[lo]), n_sub, rng, kind)
        for m in models:
            Tb[m][r] = boot[m][r] @ (vh - vl)
    return {m: (T[m], Tb[m]) for m in models}


def jsd_items(L, p, q):
    """JSD per item between two sets of shares (..., columns)."""
    m = (p + q) / 2
    def kl(a):
        return a * np.log2(np.divide(a, m, out=np.ones_like(m), where=a > 0))
    return 0.5 * per_item_sum(L, kl(p) + kl(q))


def pooled_divergence(L, xa, wa, xb, wb, rng, redraws=1000):
    """JSD per item between two pooled groups, and its expected value under no true difference,
    from random re-splits of the pooled answers at the original sizes, weights carried (D1)."""
    obs = jsd_items(L, shares(L, wa @ xa), shares(L, wb @ xb))
    x, w = np.vstack([xa, xb]), np.concatenate([wa, wb])
    order = np.argpartition(rng.random((redraws, len(w))), len(wa) - 1, axis=1)[:, :len(wa)]
    m = np.zeros((redraws, len(w)))
    np.put_along_axis(m, order, 1, 1)
    e0 = jsd_items(L, shares(L, (m * w) @ x), shares(L, ((1 - m) * w) @ x)).mean(0)
    return obs, e0
