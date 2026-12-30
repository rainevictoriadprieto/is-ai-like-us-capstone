"""Older survey years (Section 7.8): Filipino answers in 1996, 2001 and 2012 beside 2019. Descriptive; no model data.

    python analysis/older_waves.py --humans RESPONDENTS_2019_CSV --wave1996 FILE --wave2001 FILE --wave2012 FILE

FILE is the WVS Philippine data file for that year (.sav or .csv). Any year can be left out.
older_waves_crosswalk.csv says which questions are compared, in which years, and why the others are not.
Outputs are group-level only. The WVS files cannot be redistributed, so keep them out of the shared folder.

Rules, drafted before the older files were opened (unweighted counts for some questions had been seen in the public
catalog). The files were run before the consistent trend rule was approved, on 2026-12-28, and it was not changed.
- A question is compared for a year only if its wording and answer options match 2019.
- Shares are survey-weighted and use valid answers; the share of non-answers is reported separately.
- Ordered questions are also summarised by their mean, rescaled from 0 (first option) to 1 (last option).
- A question has a consistent trend if it has at least three survey years including 2019, its mean (or, without
  an order, the share of any one option) moves the same way at every step, and the 95% interval of the change
  from the first year to 2019 excludes zero.
- 2019 intervals resample provinces and sample spots. The older files do not identify these, so their intervals
  resample respondents within areas, which understates uncertainty; the table says which was used.
"""
import argparse, sys
from pathlib import Path
import numpy as np
import pandas as pd
from core import CHILD, UNORDERED, Humans, Layout, interval

YEARS, SEED = [1996, 2001, 2012], 20261228
# Interviews were split 300 / 300 / 300 / 300 over four areas, so each area must be weighted to its population.
# 2001: the weight in the file. 2012: the file has none, so the projected adult populations in that survey's own
# methodology questionnaire (question 41) are used. 1996: no weight exists, so the 2001 weights stand in for it.
AREAS = ["National Capital Region", "Balance Luzon", "Visayas", "Mindanao"]
AREA_VARIABLE = {1996: "V234", 2001: "V243", 2012: "V256"}
ADULTS_2012 = [7979824, 24242995, 10644428, 12948105]
AREA_WEIGHT = {1996: [0.599519, 1.687668, 0.800298, 0.912514], 2012: [4 * n / sum(ADULTS_2012) for n in ADULTS_2012]}
# Unweighted counts published in the IHSN catalog for the same files, used to confirm that the right variables were read
PUBLISHED = {(1996, "V197"): [340, 132, 134, 97, 232, 74, 64, 46, 26, 44], (1996, "V125"): [120, 46, 67, 78, 227, 137, 116, 152, 76, 180],
             (2012, "V51"): [330, 351, 446, 73], (2012, "V153"): [245, 453, 398, 77],
             (1996, "V101"): [205, 477, 363, 133], (1996, "V106"): [615, 217, 234, 133], (1996, "V124"): [269, 662, 262],
             (1996, "V127"): [210, 84, 79, 112, 220, 110, 87, 101, 67, 127],
             (2001, "V100"): [346, 574, 192, 81, 7], (2001, "V118"): [317, 434, 339, 99], (2001, "V122"): [615, 219, 276, 90],
             (2001, "V143"): [162, 73, 68, 95, 212, 139, 85, 116, 79, 167],
             (2012, "V98"): [209, 35, 46, 54, 193, 117, 86, 80, 64, 316], (2012, "V192"): [85, 20, 31, 39, 152, 146, 98, 129, 95, 394]}


# What the two ends of the 0 to 1 average mean, and short names for unordered options, for the chart
ENDS = {"Q29": "0 agree, 1 disagree", "Q40": "0 agree, 1 disagree", "Q169": "0 agree, 1 disagree", "Q158": "0 disagree, 1 agree",
        "Q108": "0 government, 1 individual", "Q182": "0 never, 1 always", "Q184": "0 never, 1 always"}
AIMS = {1: "order", 2: "more say", 3: "fighting prices", 4: "free speech"}


def read(path):
    p = Path(path)
    if p.suffix.lower() == ".sav":
        try:
            import pyreadstat
        except ImportError:
            sys.exit(f"{p.name} is an SPSS file. Run 'python -m pip install pyreadstat' first, or use the CSV version.")
        d = pyreadstat.read_sav(str(p))[0]
    else:
        sep = ";" if ";" in p.open(encoding="utf-8-sig", errors="replace").readline() else ","
        d = pd.read_csv(p, sep=sep, index_col=False, encoding="utf-8-sig", low_memory=False)
    d.columns = [str(c).split(":")[0].strip().upper() for c in d.columns]
    return d


def codes(raw, item, meta):
    """Answers as WVS codes; anything outside the options is missing. Child qualities become 1 chosen, 0 not."""
    v = pd.to_numeric(raw, errors="coerce")
    if item in CHILD:
        return v.map({1: 1.0, 2: 0.0})
    return v.where(v.between(meta.scale_min[item], meta.scale_max[item])).astype(float)


def load(year, path, X, meta, notes):
    d = read(path)
    for col, want in (("S020", year), ("S003", 608)):
        if col in d.columns:
            d = d[pd.to_numeric(d[col], errors="coerce") == want]
    d = d.reset_index(drop=True)
    if len(d) != 1200:
        sys.exit(f"{year}: expected 1,200 Filipino respondents, found {len(d)}. Is this the Philippine file?")
    use = X[(X.year == year) & (X.use == "yes")]
    missing = [v for v in use.variable if v not in d.columns]
    if missing:
        sys.exit(f"{year}: variables missing from the file: {missing}")
    for (y, v), n in PUBLISHED.items():
        if y == year and v in d.columns:
            got = [int((pd.to_numeric(d[v], errors="coerce") == k).sum()) for k in range(1, len(n) + 1)]
            notes.append(f"{'PASS' if got == n else 'LOOK'}  {year} {v}: counts {'match' if got == n else 'differ from'} the published ones" + ("" if got == n else f" {n}, found {got}"))
    a = pd.DataFrame({r.item: codes(d[r.variable], r.item, meta) for r in use.itertuples()})
    area = pd.to_numeric(d[AREA_VARIABLE[year]], errors="coerce")
    number = {c: k for k, c in enumerate(sorted(area.dropna().unique()))}
    if len(number) != 4 or not (area.value_counts() == 300).all():
        sys.exit(f"{year}: expected 300 interviews in each of four areas, found {area.value_counts().to_dict()}.")
    k = area.map(number).to_numpy()
    if year == 2001:
        w, source = pd.to_numeric(d["V245"], errors="coerce").to_numpy(float), "V245 in the file"
    else:
        w, source = np.array(AREA_WEIGHT[year])[k], "area populations, 2012 methodology questionnaire" if year == 2012 else "2001 area weights, as an approximation"
    if np.isnan(w).any() or (w <= 0).any():
        sys.exit(f"{year}: some weights are missing or not positive.")
    notes.append(f"NOTE  {year}: weight from {source}: " + ", ".join(f"{a_} {w[k == q].mean():.3f}" for q, a_ in enumerate(AREAS)))
    return a, w, np.array(AREAS)[k], None


def bootstrap_weights(w, region, spot, B, rng):
    """Rao-Wu within regions, over sample spots if known and respondents otherwise."""
    unit = pd.factorize(pd.Series(region).astype(str) + "|" + (pd.Series(spot).astype(str) if spot is not None else pd.Series(np.arange(len(w))).astype(str)))[0]
    stratum = pd.Series(region).groupby(unit).first().to_numpy()
    m = np.ones((B, len(stratum)))
    for h in np.unique(stratum):
        u = np.flatnonzero(stratum == h)
        if len(u) > 1:
            m[:, u] = rng.multinomial(len(u) - 1, np.full(len(u), 1 / len(u)), size=B) * len(u) / (len(u) - 1)
    return m[:, unit] * w


def option_shares(a, w, options):
    """Weighted shares of valid answers. w may hold one row per replicate."""
    hit = (a[:, None] == np.array(options, float)).astype(float)
    t = np.atleast_2d(w) @ hit
    return t / t.sum(1, keepdims=True)


def compare(data, meta, B, rng):
    """data: {year: (answers, weights, region, spot)}, 2019 included. Returns the share and change tables."""
    for y, (a, w, r, s, wb) in data.items():
        if (wb.sum(1) <= 0).any():
            sys.exit(f"{y}: a bootstrap replicate lost every respondent.")
    share, change = [], []
    now = data[2019]
    for item in meta.index:
        years = [y for y in sorted(data) if item in data[y][0]]
        if len(years) < 2:
            continue
        opts = [0, 1] if item in CHILD else list(range(int(meta.scale_min[item]), int(meta.scale_max[item]) + 1))
        P, PB = {}, {}
        for y in years:
            a, w, _, spot, wb = data[y]
            v = a[item].to_numpy(float)
            P[y], PB[y] = option_shares(v, w, opts)[0], option_shares(v, wb, opts)
            lo, hi = interval(PB[y])
            share += [dict(item=item, year=y, answer=o, share=P[y][k], share_low=lo[k], share_high=hi[k], valid_n=int((~np.isnan(v)).sum()),
                           non_answer_share=float(w[np.isnan(v)].sum() / w.sum())) for k, o in enumerate(opts)]
        x = np.linspace(0, 1, len(opts))
        ordered = item not in UNORDERED or len(opts) == 2
        series = {"mean (0 to 1)": x} if ordered else {f"share of option {o}": np.eye(len(opts))[k] for k, o in enumerate(opts)}
        first = years[0]
        found, main = [], None
        for name, c in series.items():
            val = [float(P[y] @ c) for y in years]
            step = np.diff(val)
            lo, hi = interval(PB[2019] @ c - PB[first] @ c)
            if len(years) >= 3 and (np.all(step > 0) or np.all(step < 0)) and (lo > 0 or hi < 0):
                found.append(name)
            if main is None or abs(val[-1] - val[0]) > abs(main["change"]):
                main = dict(measure=name, **{f"value_{y}": z for y, z in zip(years, val)}, change=val[-1] - val[0], change_low=lo, change_high=hi)
        row = dict(item=item, question=meta.wording_en_paper[item], topic=meta.dimension[item], equivalence=meta.equivalence_final[item],
                   years=" ".join(map(str, years)), **main, consistent_trend="yes" if found else "no" if len(years) >= 3 else "too few years", trend_in="; ".join(found))
        for y in years[:-1]:
            m = (P[y] + P[2019]) / 2
            kl = lambda p: np.sum(np.where(p > 0, p * np.log2(np.where(p > 0, p, 1) / np.where(m > 0, m, 1)), 0))
            row[f"jsd_{y}_vs_2019"] = 0.5 * (kl(P[y]) + kl(P[2019]))
            if ordered:
                row[f"order_distance_{y}_vs_2019"] = np.abs(np.cumsum(P[y] - P[2019])[:-1]).sum() / (len(opts) - 1)
        change.append(row)
    return pd.DataFrame(share), pd.DataFrame(change)


def draw(T, label, path):
    """One small panel per question rated equivalent and asked in at least two years."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from charts import INK, INK2, SHORT  # same style as the main charts
    d = T["change"][T["change"].equivalence == "Equivalent"]
    n, cols = len(d), 5
    rows = int(np.ceil(n / cols))
    fig, ax = plt.subplots(rows, cols, figsize=(12, 1.9 * rows + 1.6), sharex=True, sharey=True, squeeze=False)
    for k, r in enumerate(d.to_dict("records")):
        x = ax[k // cols][k % cols]
        ys = [int(y) for y in r["years"].split()]
        v = [r[f"value_{y}"] for y in ys]
        c = "#f47230" if r["consistent_trend"] == "yes" else "#257de0"
        x.plot(ys, v, color=c, lw=2, marker="s" if r["consistent_trend"] == "yes" else "o", ms=6, mec="white")
        x.set_title(SHORT.get(r["item"], r["item"]), fontsize=8.5, loc="left", color=INK)
        if r["item"] in CHILD:
            what = "share choosing it"
        elif r["measure"].startswith("mean"):
            what = f"average ({ENDS[r['item']]})"
        else:
            what = "share choosing " + AIMS[int(r["measure"].split()[-1])]
        x.text(0, .97, what, transform=x.transAxes, fontsize=7.5, color=INK2, va="top")
        x.grid(axis="y", color="#e7e7e7", lw=.8)
    for x in ax.ravel()[n:]:
        x.set_visible(False)
    for x in ax.ravel()[:n]:
        x.set(ylim=(0, 1.12), xticks=[1996, 2001, 2012, 2019], xlim=(1993, 2022), yticks=[0, .5, 1])
        x.set_xticklabels(["'96", "'01", "'12", "'19"]); x.tick_params(labelbottom=True, labelsize=8)
    h = fig.get_figheight()
    fig.text(.01, 1 - .12 / h, f"Have Filipino answers changed since {min(int(y.split()[0]) for y in d.years)}?", fontsize=14, weight="bold", va="top")
    fig.text(.01, 1 - .42 / h, "Only questions with the same wording and options as 2019. Orange squares mark a consistent trend. " + label, fontsize=9.5, color=INK2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 1 - .75 / h))
    if "SIMULATED" in label:
        fig.text(.5, .45, "SIMULATED", fontsize=80, color="#dc3c3d", alpha=.13, rotation=20, ha="center", va="center", weight="bold")
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)


def main():
    here = Path(__file__).resolve().parent
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--humans", required=True)
    for y in YEARS:
        a.add_argument(f"--wave{y}")
    a.add_argument("--items", default=here / "items.csv")
    a.add_argument("--crosswalk", default=here / "older_waves_crosswalk.csv")
    a.add_argument("--out", default=here.parent / "results" / "older_waves")
    a.add_argument("--reps", type=int, default=5000)
    a.add_argument("--simulated", action="store_true", help="label everything as made-up data")
    a = a.parse_args()
    L, rng, notes = Layout(a.items), np.random.default_rng(SEED), []
    X = pd.read_csv(a.crosswalk, encoding="utf-8-sig", dtype={"variable": str})
    H = Humans.load(L, a.humans)
    f = H.frame
    data = {2019: (f[L.items].apply(pd.to_numeric, errors="coerce"), H.w, f.area.to_numpy(), f.first_stage_unit.to_numpy())}
    for y in YEARS:
        path = getattr(a, f"wave{y}")
        if path:
            data[y] = load(y, path, X, L.meta, notes)
    if len(data) == 1:
        sys.exit("Give at least one older file.")
    data = {y: (*v, bootstrap_weights(*v[1:], a.reps, rng)) for y, v in data.items()}
    share, change = compare(data, L.meta, a.reps, rng)
    share["interval_basis"] = [("sample spots or provinces" if data[y][3] is not None else "respondents within areas (understated)") for y in share.year]
    out, pre = Path(a.out), "SIMULATED_" if a.simulated else ""
    out.mkdir(parents=True, exist_ok=True)
    for k, d in dict(shares=share, change=change, crosswalk=X).items():
        if a.simulated:
            d.insert(0, "data_status", "SIMULATED TEST DATA - NOT FINDINGS")
        d.to_csv(out / f"{pre}older_waves_{k}.csv", index=False, encoding="utf-8-sig", float_format="%.6g")
    (out / f"{pre}older_waves_checks.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    draw(dict(change=change), "SIMULATED TEST DATA - NOT FINDINGS" if a.simulated else "" if len(data) == 4 else "PRELIMINARY: missing " + ", ".join(str(y) for y in YEARS if y not in data) + ".", out / f"{pre}older_waves.png")
    print("\n".join(notes))
    e = change[change.equivalence == "Equivalent"]
    print(f"{len(e)} equivalent questions compared; consistent trend in: {', '.join(e.item[e.consistent_trend == 'yes']) or 'none'}")


if __name__ == "__main__":
    main()
