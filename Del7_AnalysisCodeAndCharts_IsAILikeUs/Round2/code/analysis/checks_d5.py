"""ROUND TWO. Implementation checks of Appendix D5, with 100 runs per model and language. No real model answers are used; answer sets are invented.

    python checks_d5.py basic  --humans RESPONDENTS_CSV --items ITEMS_CSV --fake FAKE_ANSWERS --kit KIT --out FOLDER
    python checks_d5.py calibrate --test h1|h2|h3 ...   (slow: 500 datasets x 1,000 replicates)
"""
import os
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(k, "1")
import argparse, itertools, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from core import *

SEED = 505
RUNS = 100
G = {}


def setup(a):
    from analyze import read_answers
    L = Layout(a.items)
    H = Humans.load(L, a.humans)
    data, _, sim, _ = read_answers(a.fake, a.kit, L.items)
    assert sim, "calibration uses fake answers only"
    main = data[(data.lang == "en") & (data.condition == "main")]
    G.update(L=L, H=H, fake={m: L.answers(g) for m, g in main.groupby("model")})
    b = [[L.items.index(i) for i in CHILD], [L.items.index("Q154"), L.items.index("Q155")]]
    G["blocks"] = b + [[n] for n in range(len(L.items)) if n not in sum(b, [])]
    G["by_fsu"] = [np.flatnonzero(H.fsu_code == u) for u in range(H.n_fsu)]


def new_answers(donor_pools, rng):
    """An answer set per row; each question block comes from a random respondent of the row's own province or spot."""
    out = np.empty((len(donor_pools), len(G["L"].items)), int)
    size = np.array([len(p) for p in donor_pools])
    for b in G["blocks"]:
        pick = np.array([p[j] for p, j in zip(donor_pools, (rng.random(len(size)) * size).astype(int))])
        out[:, b] = G["H"].ans[np.ix_(pick, b)]
    return out


def new_humans(rng):
    """A new survey sample from the population in which each real province or spot is one equally likely place."""
    H, units, strata, w = G["H"], [], [], []
    for h in np.unique(H.strata):
        u = np.flatnonzero(H.strata == h)
        units += list(rng.choice(u, len(u))); strata += [h] * len(u)
    pools = [G["by_fsu"][u] for u in units for _ in G["by_fsu"][u]]
    fsu = np.repeat(np.arange(len(units)), [len(G["by_fsu"][u]) for u in units])
    area = np.repeat(strata, [len(G["by_fsu"][u]) for u in units])
    return Humans(G["L"], new_answers(pools, rng), [H.w[p[0]] for p in pools], area, fsu, None)


def new_conversations(n, rng):
    """Conversations that answer exactly as the simulated population does."""
    H = G["H"]
    p = np.zeros(H.n_fsu)
    for h in np.unique(H.strata):
        u = np.flatnonzero(H.strata == h)
        p[u] = H.w[np.isin(H.fsu_code, u)].sum() / len(u)
    return new_answers([G["by_fsu"][u] for u in rng.choice(H.n_fsu, n, p=p / p.sum())], rng)


def one(args):
    test, i, B, n_sub = args
    rng, L = np.random.default_rng([SEED, {"h1": 1, "h2": 2, "h3": 3}[test], i]), G["L"]
    H = new_humans(rng)
    if test in ("h1", "h2"):
        c, cw = H.draws(B, rng)
        wb = c * cw
        v, vb = option_value(L, H.w @ H.x), option_value(L, wb @ H.x)
        sets = [loadings(L, new_conversations(RUNS, rng), "primary") for _ in range(2)]
        s = [(M.mean(0) @ v, np.einsum("ij,ij->i", resample_mean(M, B, rng), vb)) for M in sets]
        if test == "h2":
            T, Tb = s[1][0] - s[0][0], s[1][1] - s[0][1]
        else:
            T = wmean(respondent_scores(L, H.ans, H.w, ["primary"], x=H.x)["primary"], H.w)[0] - s[0][0]
            Tb = wmean(respondent_scores(L, H.ans, wb, ["primary"], x=H.x)["primary"], wb) - s[0][1]
        return [dict(test=test, case="main", dataset=i, T=T, p=null_centred_p(T, Tb), p_mean=mean_centred_p(T, Tb), se=Tb.std(), shift=Tb.mean() - T)]
    out = []
    area = H.strata[H.fsu_code]
    real = G["H"].strata[G["H"].fsu_code]
    loads = {m: loadings(L, a, "primary") for m, a in G["fake"].items()}
    for case in ("labels permuted within areas", "labels permuted across the whole sample"):
        for var in H3_PAIRS:
            lab = G["H"].groups[var].to_numpy(object)
            new = np.empty(len(area), object)
            for h in (np.unique(area) if "within" in case else [None]):
                k, src = (area == h, real == h) if h is not None else (np.ones(len(area), bool), np.ones(len(real), bool))
                new[k] = rng.choice(lab[src], k.sum())
            r = group_gap(L, H, var, loads, B, rng, n_sub, labels=new)
            T, Tb = np.mean([x[0] for x in r.values()]), np.mean([x[1] for x in r.values()], 0)
            out.append(dict(test=f"h3 {var}", case=case, dataset=i, T=T, p=null_centred_p(T, Tb), p_mean=mean_centred_p(T, Tb), se=Tb.std(), shift=Tb.mean() - T))
    return out


def calibrate(a):
    with ProcessPoolExecutor(a.workers, initializer=setup, initargs=(a,)) as ex:
        rows = list(itertools.chain.from_iterable(ex.map(one, [(a.test, i, a.reps, a.subsamples) for i in range(a.start, a.start + a.datasets)], chunksize=2)))
    pd.DataFrame(rows).to_csv(Path(a.out) / f"calibration_{a.test}_{a.start}.csv", index=False)


def report(a):
    """Summarises the saved calibration runs."""
    d = pd.concat(pd.read_csv(p) for p in sorted(Path(a.out).glob("calibration_h*.csv")))
    g = d.groupby(["test", "case"])
    t = pd.DataFrame({"datasets": g.size(), "rejection_rate_at_.05": g.p.apply(lambda p: (p < .05).mean()), "rejection_rate_at_.007": g.p.apply(lambda p: (p < .05 / 7).mean()),
                      "rejection_rate_at_.05, centred on mean": g.p_mean.apply(lambda p: (p < .05).mean()), "rejection_rate_at_.007, centred on mean": g.p_mean.apply(lambda p: (p < .05 / 7).mean()),
                      "mean_p (.5 expected)": g.p.mean(), "p_below_.25": g.p.apply(lambda p: (p < .25).mean()), "p_above_.75": g.p.apply(lambda p: (p > .75).mean()),
                      "mean_T (0 expected)": g["T"].mean(), "sd_of_T": g["T"].std(), "mean_bootstrap_se": g.se.mean(), "mean_bootstrap_shift": g["shift"].mean()})
    t["se_over_sd"] = t.mean_bootstrap_se / t.sd_of_T
    t.reset_index().round(5).to_csv(Path(a.out) / "check3_null_calibration.csv", index=False)
    print(t.round(4).T.to_string())


def basic(a):
    L, H, rows = G["L"], G["H"], []
    rng = np.random.default_rng(SEED)
    def add(name, ok, detail): rows.append(dict(check=name, result="PASS" if ok else "LOOK", detail=detail)); print(rows[-1])
    n = {str(k): int(v) for k, v in pd.Series(H.strata).value_counts().items()}
    add("1 First-stage units per area", n == {"National Capital Region": 30, "Balance Luzon": 10, "Mindanao": 6, "Visayas": 5}, json.dumps(n))
    c, cw = H.draws(50000, rng)
    q, qb = shares(L, H.w @ H.x), (c.mean(0) * cw) @ H.x / H.w.sum()
    add("1 Replicate weights average to the survey weights", np.abs((c.mean(0) * cw) / H.w - 1).max() < .02, f"largest relative difference {np.abs((c.mean(0) * cw) / H.w - 1).max():.4f}")
    add("1 Replicates reproduce the full-sample shares on average", np.abs(q - qb).max() < .002, f"largest difference in any answer share {np.abs(q - qb).max():.5f}")
    # Appendix C's worked figures
    f = 1 - closeness(np.array([.053, .947]))
    p, r = np.array([.8, .2]), np.array([.053, .947]); m = (p + r) / 2
    j = .5 * np.sum(p * np.log2(p / m) + r * np.log2(r / m))
    add("2 Appendix C figures (.85, .03, .48)", np.allclose([*f, j], [.85, .03, .48], atol=.01), f"{f[0]:.3f}, {f[1]:.3f}, {j:.3f}")
    # Four people, one yes/no question, weights 1, 1, 2, 4: answers 1, 1, 1, 0
    ans = np.repeat(H.ans[:1], 4, 0); k = L.items.index("Q150"); ans[:, k] = [L.col["Q150", o] for o in "1112"]
    T = Humans(L, ans, [1, 1, 2, 4], list("aabb"), list("wxyz"), None)
    L.specs["one"] = np.eye(len(L.items))[k]
    got = respondent_scores(L, T.ans, T.w, ["one"], x=T.x)["one"][0]
    g = lambda q: 1 - (1 - .5 * ((1 + q) * np.log2(1 + q) - (q * np.log2(q) if q else 0)))
    want = [g(3 / 7), g(3 / 7), g(2 / 6), g(0)]
    add("2 Small dataset worked by hand", np.allclose(got, want) and np.isclose(wmean(got, T.w), (want[0] + want[1] + 2 * want[2] + 4 * want[3]) / 8), "leave-one-out shares 3/7, 3/7, 2/6, 0")
    # The same statistic by plain loops, and with literal re-weighting, on a real-sized replicate
    c, cw = H.draws(3, rng); w = (c * cw)[1]
    fast = respondent_scores(L, H.ans, w, ["primary"], x=H.x)["primary"][0]
    df = pd.DataFrame(H.ans)
    for i in np.flatnonzero(w)[[0, 400, -1]]:
        s = 0
        for n_, a_ in enumerate(L.specs["primary"]):
            if a_:
                o = np.arange(len(w)) != i
                s += a_ * g(w[o & (df[n_] == df[n_][i])].sum() / w[o].sum())
        assert abs(s - fast[i]) < 1e-9
    add("2 Leave-one-out scores in a replicate match plain loops", True, "three respondents, difference below 1e-9")
    from analyze import Analysis
    data = pd.concat([pd.DataFrame([[L.options[i][x - L.start[n]] for n, i in enumerate(L.items) for x in [row[n]]] for row in A], columns=L.items).assign(model=m, lang="en", condition="main") for m, A in G["fake"].items()])
    A = Analysis(L, H, data, 40, 200, 1)
    h, (_, _, sb) = A.humans_score()["primary"], A.model_score("gpt")
    M, b = A.cell_loads("gpt"), 17
    slow = wmean(respondent_scores(L, H.ans, A.wb[b], ["primary"])["primary"], A.wb[b])[0] - (A.counts["gpt", "en", "main"][b] @ M / RUNS) @ option_value(L, A.wb[b] @ H.x)
    add("2 One Filipino replicate serves both sides of a statistic", abs(slow - (h[2][b] - sb[b])) < 1e-12, "replicate rebuilt step by step gives the same H1 value")
    x = np.array([.001, .04, 1, 1, .03, .005, .2])
    add("2 Holm adjustment", np.allclose(holm(x), [.007, .16, 1, 1, .15, .03, .6]), "worked by hand; two tests entered as 1")
    worse = all((holm(np.where(np.isin(range(7), [2, 3]), rng.random(7), y)) <= holm(np.where(np.isin(range(7), [2, 3]), 1, y)) + 1e-12)[[0, 1, 4, 5, 6]].all() for y in rng.random((5000, 7)) ** 3)
    add("2 Filling in missing tests never raises an adjusted p", bool(worse), "5,000 random sets of p-values")
    loads = {m: loadings(L, x_, "primary") for m, x_ in G["fake"].items()}
    base = {}
    for ns in (100, 200, 400, 5000):
        for v in H3_PAIRS:
            t = [np.mean([r[0] for r in group_gap(L, H, v, loads, 1, np.random.default_rng([ns, s]), ns).values()]) for s in range(8 if ns < 5000 else 1)]
            base[ns, v] = (np.mean(t), np.std(t))
    for v in H3_PAIRS:
        add(f"4 Number of subsamples, {v}", base[200, v][1] < .001, "; ".join(f"{ns}: {base[ns, v][0]:+.4f} (redraw SD {base[ns, v][1]:.4f})" for ns in (100, 200, 400)) + f"; 5,000: {base[5000, v][0]:+.4f}")
    # Bias correction: two samples from one distribution
    a_, res = L.specs["primary"], {}
    pw = H.w / H.w.sum()
    for size in (30, 81):
        t = []
        for _ in range(100):
            i, j2 = rng.choice(1200, size, p=pw), rng.choice(1200, 1119, p=pw)
            o, e = pooled_divergence(L, H.x[i], np.ones(size), H.x[j2], np.ones(1119), rng, 1000 if a.reps >= 1000 else 200)
            t.append((o @ a_, (o - e) @ a_))
        t = np.array(t); se = t[:, 1].std() / 10
        add(f"5 Bias correction, groups of {size} and 1,119", abs(t[:, 1].mean()) < 4 * se, f"average divergence {t[:, 0].mean():.4f} before, {t[:, 1].mean():+.5f} after (standard error {se:.5f})")
    pd.DataFrame(rows).to_csv(Path(a.out) / "checks_1_2_4_5.csv", index=False)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("action", choices=["basic", "calibrate", "report"]); a.add_argument("--test", choices=["h1", "h2", "h3"])
    for k in ("humans", "items", "fake", "kit"): a.add_argument("--" + k)
    a.add_argument("--out", required=True); a.add_argument("--datasets", type=int, default=500); a.add_argument("--start", type=int, default=0)
    a.add_argument("--reps", type=int, default=1000); a.add_argument("--subsamples", type=int, default=200); a.add_argument("--workers", type=int, default=os.cpu_count())
    a = a.parse_args(); Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.action == "report": report(a)
    else:
        setup(a); dict(basic=basic, calibrate=calibrate)[a.action](a)
