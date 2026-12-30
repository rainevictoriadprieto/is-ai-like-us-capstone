#!/usr/bin/env python3
"""Prepare the Filipino human reference from the WVS Wave 7 Philippines file.

Implements Sections 7.1, 7.2 and Appendices A and D1 of the working paper.

    python prepare_human_reference.py WVS_file.csv items.csv OUTPUT_FOLDER

Needs Python 3.10+ with pandas and numpy. No random numbers are used, so the
same inputs always give the same outputs. The script stops if a check fails.

Writes
  private/respondents_v2.csv      one row per respondent. DO NOT SHARE OR UPLOAD:
                                  the WVS terms do not allow redistribution.
  item_distributions_v2.csv       weighted answer shares, nationally and per subgroup
  typicality_profiles_v2.csv      mean and spread of respondents' typicality
  checks_v2.txt                   every check, with its result
"""
import hashlib, sys
from pathlib import Path
import numpy as np
import pandas as pd

VERSION = "v2"  # v2: equivalence ratings agreed with the second rater, 23 December 2026
NR = "NR"  # non-substantive: don't know (-1), no answer (-2), missing (-5)
CHILD_ALL = [f"Q{i}" for i in range(7, 18)]
CHILD = ["Q8", "Q12", "Q14", "Q15", "Q16", "Q17"]

# Dimension -> candidate scoring units; a unit with several items is the mean of its
# items (7.1). Only items marked in_primary = yes in items.csv are scored, so if a
# rating changes after the second rater, edit items.csv and rerun.
CANDIDATE_UNITS = {
    "Self versus community": [["Q8", "Q14", "Q15", "Q17"], ["Q37"], ["Q40"], ["Q108"]],
    "Authority and tradition": [["Q45"], ["Q69"], ["Q169"], ["Q184"]],
    "Care and reciprocity": [["Q12", "Q16"], ["Q38"], ["Q57"]],
    "Fairness and equality": [["Q29"], ["Q33"], ["Q34"], ["Q106"], ["Q182"]],
    "Openness to change versus security": [["Q42"], ["Q150"], ["Q154", "Q155"], ["Q158"]],
}

AREA_BY_WEIGHT = {0.550392: "National Capital Region", 1.787024: "Balance Luzon",
                  0.762895: "Visayas", 0.899689: "Mindanao"}
LANG = {"fil": "Filipino", "ceb": "Cebuano", "hil": "Hiligaynon", "war": "Waray",
        "ilo": "Ilocano", "tsg": "Tausug", "bik": "Bikol"}
SUBGROUPS = ["sex", "age_group", "education", "income", "social_class",
             "residence", "area", "religion"]

# Published in the paper (Appendix A, Table A2)
EXPECTED = {
    "sex": {"Women": 600, "Men": 600},
    "age_group": {"18-29": 273, "30-44": 384, "45-59": 315, "60 and over": 228},
    "education": {"Primary or less": 401, "Secondary": 525, "Post-secondary or tertiary": 274},
    "income": {"Steps 1-3": 394, "Steps 4-7": 725, "Steps 8-10": 81},
    "social_class": {"Upper or upper middle": 258, "Lower middle": 512, "Working": 170, "Lower": 259},
    "residence": {"Urban": 690, "Rural": 510},
    "area": {a: 300 for a in AREA_BY_WEIGHT.values()},
    "religion": {"Catholic": 932, "Other Christian": 135, "Muslim": 75, "Other religion or none": 54},
}

log = []
def check(name, ok, detail=""):
    log.append(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    if not ok:
        print("\n".join(log)); sys.exit(f"Check failed: {name}")

def band(s, edges):
    """edges: list of (low, high, label); anything outside becomes missing."""
    out = pd.Series(pd.NA, index=s.index, dtype="object")
    for lo, hi, label in edges:
        out[s.between(lo, hi)] = label
    return out

def jsd_one_answer(q):
    """JSD between 'all weight on one option' and a distribution giving it share q (D1)."""
    q = np.asarray(q, float)
    qlogq = np.where(q > 0, q * np.log2(np.where(q > 0, q, 1)), 0)
    return 1 - 0.5 * ((1 + q) * np.log2(1 + q) - qlogq)

def answer_shares(ans, w, leave_one_out):
    """Weighted share of the group giving the same answer as each respondent."""
    same = w.groupby(ans).transform("sum")
    return (same - w) / (w.sum() - w) if leave_one_out else same / w.sum()

def typicality(items, w, units):
    """Respondent-level typicality, each member scored against the rest of the group."""
    div = {i: jsd_one_answer(answer_shares(items[i], w, True)) for u in units for i in u}
    per_unit = np.column_stack([np.mean([div[i] for i in u], axis=0) for u in units])
    return pd.Series(1 - per_unit.mean(axis=1), index=items.index)

def wmean(x, w): return float(np.sum(x * w) / np.sum(w))
def wsd(x, w): return float(np.sqrt(np.sum(w * (x - wmean(x, w)) ** 2) / np.sum(w)))
def wquantile(x, w, p):
    o = np.argsort(x.values); cw = np.cumsum(w.values[o]) / w.sum()
    return float(x.values[o][min(np.searchsorted(cw, p), len(o) - 1)])

def main(raw_path, items_path, out_dir):
    out = Path(out_dir); (out / "private").mkdir(parents=True, exist_ok=True)
    meta = pd.read_csv(items_path, encoding="utf-8-sig").set_index("item_code")
    scored = set(meta.index[meta.in_primary == "yes"])
    # Sensitivity version: partly equivalent items added (Sections 7.1 and 8.5)
    wider = set(meta.index[meta.in_partly_equivalent_sensitivity == "yes"])
    def primary_units(keep):
        units = [[i for i in CHILD if i in keep]] + [[i] for i in meta.index if i in keep and i not in CHILD]
        return [u for u in units if u]
    dimensions = {dim: [k for u in units if (k := [i for i in u if i in scored])]
                  for dim, units in CANDIDATE_UNITS.items()}
    # Primary score: the child battery is one unit, every other item its own (Appendix D1)
    primary = primary_units(scored)
    # Data rows carry one more field than the header, so index_col=False is essential:
    # without it every column shifts by one.
    raw = pd.read_csv(raw_path, sep=";", index_col=False, encoding="utf-8-sig", low_memory=False)
    log.append(f"Input SHA-256: {hashlib.sha256(Path(raw_path).read_bytes()).hexdigest()}")
    log.append(f"Version field in the file: {raw.version.iloc[0]}; DOI field: {raw.doi.iloc[0]}\n")

    # --- structure ---------------------------------------------------------
    check("1,200 rows, unique respondent numbers", len(raw) == 1200 and raw.D_INTERVIEW.is_unique)
    check("Philippines, 2019 only", (raw.B_COUNTRY_ALPHA == "PHL").all() and (raw.A_YEAR == 2019).all())
    check("Fieldwork 3-9 December 2019", raw.J_INTDATE.min() == 20191203 and raw.J_INTDATE.max() == 20191209)
    check("All respondents 18 or older", raw.Q262.min() >= 18, f"{raw.Q262.min():.0f}-{raw.Q262.max():.0f}")

    d = pd.DataFrame({"respondent_id": raw.D_INTERVIEW.astype("int64"), "weight": raw.W_WEIGHT})
    d["area"] = raw.W_WEIGHT.round(6).map(AREA_BY_WEIGHT)
    d["sample_spot"] = raw.I_PSU.astype(int)
    d["province_code"] = raw.N_REGION_WVS.astype(int)
    # First-stage unit for the Rao-Wu bootstrap: spot in NCR, province elsewhere (D3)
    d["first_stage_unit"] = np.where(d.area == "National Capital Region",
                                     "spot_" + d.sample_spot.astype(str),
                                     "prov_" + d.province_code.astype(str))
    d["interview_language"] = raw.LNGE_ISO.map(LANG)
    fsu = d.groupby("area").first_stage_unit.nunique().to_dict()
    check("First-stage units: NCR 30, Balance Luzon 10, Visayas 5, Mindanao 6",
          fsu == {"National Capital Region": 30, "Balance Luzon": 10, "Visayas": 5, "Mindanao": 6}, str(fsu))
    check("120 sample spots of 10, each in one area and province",
          (d.groupby("sample_spot").size() == 10).all() and d.sample_spot.nunique() == 120
          and d.groupby("sample_spot")[["area", "province_code"]].nunique().max().max() == 1)
    check("Weights sum to 1,200", abs(d.weight.sum() - 1200) < 0.01, f"{d.weight.sum():.4f}")
    # 2019 projected adults per area, technical report, weighting section
    pop = {"National Capital Region": 9102379, "Balance Luzon": 29553764, "Visayas": 12616749, "Mindanao": 14879039}
    err = max(abs(d.weight[d.area == a].sum() / 1200 - p / 66151930) for a, p in pop.items())
    check("Weighted area shares match the technical report", err < 1e-5, f"largest difference {err:.1e}")
    check("541 Filipino-language and 382 Cebuano interviews",
          (d.interview_language == "Filipino").sum() == 541 and (d.interview_language == "Cebuano").sum() == 382)

    # --- subgroups (Table A2) ----------------------------------------------
    d["age"] = raw.Q262.astype(int)
    d["sex"] = raw.Q260.map({1: "Men", 2: "Women"})
    d["age_group"] = band(raw.Q262, [(18, 29, "18-29"), (30, 44, "30-44"), (45, 59, "45-59"), (60, 120, "60 and over")])
    d["education"] = band(raw.Q275, [(0, 1, "Primary or less"), (2, 3, "Secondary"), (4, 8, "Post-secondary or tertiary")])
    d["income"] = band(raw.Q288, [(1, 3, "Steps 1-3"), (4, 7, "Steps 4-7"), (8, 10, "Steps 8-10")])
    d["social_class"] = band(raw.Q287, [(1, 2, "Upper or upper middle"), (3, 3, "Lower middle"), (4, 4, "Working"), (5, 5, "Lower")])
    d["residence"] = raw.H_URBRURAL.map({1: "Urban", 2: "Rural"})
    d["religion"] = raw.Q289.map({1: "Catholic", 2: "Other Christian", 8: "Other Christian",
                                  5: "Muslim", 0: "Other religion or none", 9: "Other religion or none"})
    for v in SUBGROUPS:
        got = d[v].value_counts().to_dict()
        check(f"Subgroup sizes match Table A2: {v}", got == EXPECTED[v], str(got))
    check("Income bands equal the WVS recode Q288R",
          (d.income.map({"Steps 1-3": 1, "Steps 4-7": 2, "Steps 8-10": 3}) == raw.Q288R).all())
    complete = d[SUBGROUPS].notna().all(axis=1)
    d["complete_demographics"] = complete.astype(int)
    check("1,195 respondents with complete demographics", complete.sum() == 1195)

    # --- items ---------------------------------------------------------------
    ans = pd.DataFrame(index=raw.index)
    for c in meta.index:
        v = raw[c]
        if c in CHILD:
            check(f"{c} codes valid", v.isin([1, 2]).all())
            ans[c] = v.map({1: "1", 2: "0"})
        else:
            lo, hi = meta.scale_min[c], meta.scale_max[c]
            check(f"{c} codes valid", (v.between(lo, hi) | v.isin([-1, -2, -5])).all(),
                  f"{int((v < 0).sum())} non-substantive")
            ans[c] = np.where(v < 0, NR, v.astype(int).astype(str))
    placed = {i: dim for dim, units in CANDIDATE_UNITS.items() for u in units for i in u}
    check("29 items; dimensions agree with items.csv; every scored item has a dimension",
          len(meta) == 29 and scored <= set(placed) and all(meta.dimension[i] == x for i, x in placed.items()))
    log.append(f"NOTE  Scored: {len(scored)} items in {len(primary)} primary units (drafts before the second rating: 23 in 18); "
               + "units per dimension " + ", ".join(str(len(u)) for u in dimensions.values()) + " (before: 4, 3, 2, 5, 4)")
    picks = raw[CHILD_ALL].eq(1).sum(axis=1)
    d["child_qualities_chosen"] = picks
    d["child_over_five"] = (picks > 5).astype(int)
    log.append(f"NOTE  {(picks > 5).sum()} respondents are recorded with more than five child qualities; kept as recorded")
    autonomy = raw.Q8.eq(1).astype(int) + raw.Q14.eq(1) - raw.Q15.eq(1) - raw.Q17.eq(1)
    check("Autonomy index recomputes WVS Y003 for everyone", (autonomy == raw.Y003).all())
    pair = pd.DataFrame({"a": raw.Q154, "b": raw.Q155})
    pm = np.where(pair.isin([1, 3]).all(axis=1), 1, np.where(pair.isin([2, 4]).all(axis=1), 3, 2))
    check("Post-materialism index recomputes WVS Y002 for everyone", (pm == raw.Y002).all())
    d["autonomy_index"], d["postmaterialism_index"] = autonomy, pm

    d = pd.concat([d, ans], axis=1)
    # Direction scores, 0-1, turned to the pole named in Table A1 (for reading items only)
    for c in meta.index:
        rev, lo, hi = meta.reverse_coded[c], meta.scale_min[c], meta.scale_max[c]
        if rev in ("yes", "no") and c not in CHILD:
            s = (raw[c].where(raw[c] > 0) - lo) / (hi - lo)
            d[f"{c}_score"] = (1 - s if rev == "yes" else s).round(4)

    # --- typicality of Filipino respondents (D1) ----------------------------
    d["typicality"] = typicality(ans, d.weight, primary)
    d["typicality_with_partly"] = typicality(ans, d.weight, primary_units(wider))
    names = {"typicality": primary, "typicality_with_partly": primary_units(wider)}
    for k, (dim, units) in enumerate(dimensions.items(), 1):
        d[f"typicality_d{k}"] = typicality(ans, d.weight, units); names[f"typicality_d{k}"] = units
    label = dict(zip(names, ["All primary units", "Primary plus partly equivalent items"] + list(dimensions)))

    # Independent check: brute-force the first respondents straight from the JSD definition
    for i in [0, 599, 1199]:
        rest = d.index != i; tot = []
        for u in primary:
            js = []
            for c in u:
                q = d.weight[rest].groupby(ans.loc[rest, c]).sum() / d.weight[rest].sum()
                q = q.reindex(sorted(set(q.index) | {ans.loc[i, c]})).fillna(0)
                p = pd.Series(0.0, index=q.index); p[ans.loc[i, c]] = 1; m = (p + q) / 2
                js.append(sum(0.5 * x[k] * np.log2(x[k] / m[k]) for x in (p, q) for k in q.index if x[k] > 0))
            tot.append(np.mean(js))
        check(f"Typicality matches a direct calculation, row {i + 1}", abs(1 - np.mean(tot) - d.typicality[i]) < 1e-10)

    # --- aggregates ----------------------------------------------------------
    groups = [("National", "All respondents", pd.Series(True, index=d.index))]
    groups += [(v, g, d[v] == g) for v in SUBGROUPS for g in EXPECTED[v]]
    groups += [("Interview language (H2 check)", "Filipino", d.interview_language == "Filipino")]
    dist, prof = [], []
    for var, g, m in groups:
        m = m.fillna(False).astype(bool); w = d.weight[m]
        for c in meta.index:
            lo, hi = int(meta.scale_min[c]), int(meta.scale_max[c])
            for k in [str(x) for x in range(lo, hi + 1)] + ([] if c in CHILD else [NR]):
                hit = ans.loc[m, c] == k
                valid = ans.loc[m, c] != NR
                dist.append([var, g, c, k, int(hit.sum()), int(m.sum()), w[hit].sum() / w.sum(),
                             np.nan if k == NR else w[hit].sum() / w[valid].sum()])
        for t, units in names.items():
            nat, own = d.loc[m, t], typicality(ans[m], w, units)
            prof.append([var, g, int(m.sum()), label[t], wmean(nat, w), wsd(nat, w),
                         wquantile(nat, w, .1), wquantile(nat, w, .5), wquantile(nat, w, .9),
                         wmean(own, w), wsd(own, w)])
    dist = pd.DataFrame(dist, columns=["variable", "group", "item_code", "answer", "n_unweighted",
                                       "group_n", "share_weighted", "share_weighted_valid"])
    prof = pd.DataFrame(prof, columns=["variable", "group", "group_n", "measure", "mean_vs_all_filipinos",
                                       "sd_vs_all_filipinos", "p10", "median", "p90",
                                       "mean_vs_own_group", "sd_vs_own_group"])
    s = dist.groupby(["variable", "group", "item_code"]).share_weighted.sum()
    check("Every distribution sums to 1", np.allclose(s, 1))

    d.to_csv(out / "private" / f"respondents_{VERSION}.csv", index=False)
    dist.round(6).to_csv(out / f"item_distributions_{VERSION}.csv", index=False)
    prof.round(4).to_csv(out / f"typicality_profiles_{VERSION}.csv", index=False)
    (out / f"checks_{VERSION}.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))

if __name__ == "__main__":
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])
