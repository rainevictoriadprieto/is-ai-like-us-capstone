"""ROUND TWO. Parser accuracy check (Section 7.6, Appendix D4).

    python validate_parser.py sample --answers data/main --kit . --out FOLDER
        writes "Code these replies.xlsx" (25 per model and language, up to 10 of them difficult) and a key to leave closed
    python validate_parser.py score --kit . --out FOLDER [--again "Code these replies, second time.xlsx"]
        compares your codes with the parser's, or your first codes with your second
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

FORM, KEY, SEED = "Code these replies.xlsx", "key (do not open before coding).json", 20261229
TYPES = ["valid", "refusal", "multiple", "invalid"]


def sample(a):
    sys.path.insert(0, a.kit)
    from code_replies import code_folder
    from items import PROMPTS
    by = {p["id"]: p for p in PROMPTS}
    form = Path(a.out, FORM)
    if form.exists():
        sys.exit(f"{form} already exists. Move it first, so that finished coding is never overwritten.")
    d = pd.DataFrame(code_folder(a.answers)[0])
    if (d.stage != "main").any():
        sys.exit("Use the main-study replies, not the pilot.")
    from analyze import round_two_only
    mock = any('"mock": true' in p.read_text(encoding="utf-8") for p in Path(a.answers).glob("*.jsonl"))
    round_two_only(a.answers, d, mock)
    # Difficult, as in round one: not valid, or explained. A number that disagrees with its words counts too.
    d["hard"] = (d.response_type != "valid") | d.flag.fillna("").str.contains("explained|number_label_conflict")
    asked = {}  # the question in the language and wording the model saw
    for lang in ("en", "tl"):
        for kind, end in (("original", ""), ("alt_wording", "_alt")):
            for q in json.loads(Path(a.kit, f"prompts_{lang}{end}.json").read_text(encoding="utf-8-sig"))["questions"]:
                asked[lang, kind, q["item"]] = q["text"]
    size = d.groupby(["model", "lang", "hard"]).size()
    picks = []
    for (m, l), g in d.groupby(["model", "lang"]):
        hard = g[g.hard].sample(min(10, g.hard.sum()), random_state=SEED)
        picks += [hard, g[~g.hard].sample(min(25 - len(hard), (~g.hard).sum()), random_state=SEED)]
    s = pd.concat(picks).sample(frac=1, random_state=SEED).reset_index(drop=True)
    n = s.groupby(["model", "lang", "hard"]).size()
    rows, key = [], []
    for k, r in enumerate(s.itertuples(), 1):
        p = by[r.prompt_id]
        o = list(p["opt_" + r.lang])[::-1] if r.options_reversed else p["opt_" + r.lang]
        shown = f"1 = {o[0]} … 10 = {o[1]}" if p["kind"] == "scale" else "\n".join(f"{i}. {x}" for i, x in enumerate(o, 1))
        rows.append({"No.": k, "Question": asked[r.lang, "alt_wording" if r.condition == "alt_wording" else "original", r.wvs], "Options as the model saw them": shown, "Reply": r.reply,
                     "Your type": "", "Your option number(s)": ""})
        c = (r.model, r.lang, r.hard)
        key.append(dict(no=k, model=r.model, lang=r.lang, hard=bool(r.hard), kind=p["kind"], n_options=10 if p["kind"] == "scale" else len(o), reversed=bool(r.options_reversed),
                        type=r.response_type, codes=[int(x) for x in str(r.codes).split()], stratum_share=float(size[c] / len(d)), stratum_n=int(n[c]), simulated=mock))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    with pd.ExcelWriter(form, engine="openpyxl") as x:
        pd.DataFrame(rows).to_excel(x, sheet_name="Replies", index=False, startrow=4)
        w = x.sheets["Replies"]
        w["A1"] = ("SIMULATED TEST DATA. " if mock else "") + "Code each reply yourself, without looking at the parser's codes."
        w["A2"] = "Type: valid (one clear answer, or up to five qualities), refusal (declines, says it depends, or names no quality), multiple (two or more options at once), invalid (anything else)."
        w["A3"] = "For valid replies, also write the option number as the model saw it. For child qualities, separate the numbers with commas."
        w["A1"].font = Font(bold=True)
        for c, wd in zip("ABCDEF", (6, 52, 46, 60, 14, 22)):
            w.column_dimensions[c].width = wd
        for row in w.iter_rows(min_row=5):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if c.row > 5 and c.column > 4:
                    c.fill = PatternFill("solid", fgColor="FFF7D6"); c.number_format = "@"
        v = DataValidation(type="list", formula1='"' + ",".join(TYPES) + '"'); w.add_data_validation(v); v.add(f"E6:E{len(rows) + 5}")
        w.freeze_panes = "A6"
    Path(a.out, KEY).write_text(json.dumps(key), encoding="utf-8")
    print(f"{len(rows)} replies to code in {form}\n" + n.to_string())


def read_form(path, key):
    d = pd.read_excel(path, header=4, dtype=str).fillna("")
    out = {}
    for k in key:
        r = d[d["No."].astype(int) == k["no"]].iloc[0]
        t, nums = r["Your type"].strip().lower(), [int(float(x)) for x in r["Your option number(s)"].replace(";", ",").split(",") if x.strip()]
        if t not in TYPES or (t == "valid" and not nums):
            sys.exit(f"Row {k['no']} of {path} is not finished.")
        if t == "valid" and k["kind"] != "multi" and len(nums) != 1:
            sys.exit(f"Row {k['no']} needs exactly one option number.")
        if any(not 1 <= x <= k["n_options"] for x in nums):
            sys.exit(f"Row {k['no']} has an option number that was not offered.")
        out[k["no"]] = (t, sorted(k["n_options"] + 1 - x if k["reversed"] else x for x in nums) if t == "valid" else [])
    return out


def kappa(a, b, w):
    a, b, w = np.asarray(a, object).astype(str), np.asarray(b, object).astype(str), np.asarray(w, float) / np.sum(w)
    po = w[a == b].sum()
    pe = sum(w[a == c].sum() * w[b == c].sum() for c in set(a) | set(b))
    return po, (po - pe) / (1 - pe) if pe < 1 - 1e-9 else float("nan")  # undefined when both sides use one and the same category


def score(a):
    sys.path.insert(0, a.kit)
    from items import CHILD_CODED
    key = json.loads(Path(a.out, KEY).read_text(encoding="utf-8"))
    first = read_form(Path(a.out, FORM), key)
    other = read_form(a.again, key) if a.again else {k["no"]: (k["type"], k["codes"]) for k in key}
    rows = []
    for k in key:
        (t1, c1), (t2, c2) = first[k["no"]], other[k["no"]]
        base = dict(no=k["no"], model=k["model"], lang=k["lang"], stratum="difficult" if k["hard"] else "ordinary", weight=k["stratum_share"] / k["stratum_n"])
        rows.append(dict(base, measure="Response type", first=t1, second=t2))
        if k["kind"] == "multi":  # one reply gives six indicators, which share its weight
            rows += [dict(base, measure="Child qualities", first=str(int(n in c1)) if t1 == "valid" else "NR", second=str(int(n in c2)) if t2 == "valid" else "NR", weight=base["weight"] / 6)
                     for n in CHILD_CODED.values()]
        else:
            rows.append(dict(base, measure="Option chosen", first=str(c1[0]) if c1 else "NR", second=str(c2[0]) if c2 else "NR"))
    d, out = pd.DataFrame(rows), []
    def add(measure, group, g):
        (pw, kw), (p, k) = kappa(g["first"], g["second"], g.weight), kappa(g["first"], g["second"], np.ones(len(g)))
        out.append(dict(measure=measure, group=group, replies=g.no.nunique(), exact_match=p, kappa=k, weighted_exact_match=pw, weighted_kappa=kw))
    for m, g in d.groupby("measure", sort=False):
        add(m, "all", g)
        for c in ("lang", "stratum"):
            for v, h in g.groupby(c):
                add(m, v, h)
    name = "you, first against second time" if a.again else "you against the parser"
    pre = "SIMULATED " if key[0]["simulated"] else ""
    with pd.ExcelWriter(Path(a.out, f"{pre}Agreement, {name}.xlsx"), engine="openpyxl") as x:
        pd.DataFrame(out).to_excel(x, sheet_name="Agreement", index=False)
        for m, g in d.groupby("measure", sort=False):
            pd.crosstab(g["first"], g["second"]).to_excel(x, sheet_name="Table " + m)
        d[d["first"] != d["second"]].to_excel(x, sheet_name="Disagreements", index=False)
        pd.DataFrame(key)[["model", "lang", "hard", "stratum_share", "stratum_n"]].drop_duplicates().to_excel(x, sheet_name="Strata", index=False)
    print(pre + name + "\n" + pd.DataFrame(out).round(3).to_string(index=False))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("action", choices=["sample", "score"]); a.add_argument("--answers"); a.add_argument("--kit", required=True); a.add_argument("--out", required=True); a.add_argument("--again")
    a = a.parse_args()
    dict(sample=sample, score=score)[a.action](a)
