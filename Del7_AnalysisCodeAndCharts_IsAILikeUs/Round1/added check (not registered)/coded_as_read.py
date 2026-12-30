"""ADDED CHECK, NOT REGISTERED (written 2026-12-28, after the main results were seen).

Reruns the locked analysis with a few Llama replies coded as a person reads them. The locked codes and results stay
the main ones. Nothing in the locked files is changed: the codes are replaced in memory only.

    python coded_as_read.py KIT_FOLDER RESPONDENTS_CSV
"""
import sys
from pathlib import Path
import pandas as pd
kit, humans = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path[:0] = [str(kit / "analysis"), str(kit)]
import analyze as A
from code_replies import code_folder
from core import Humans, Layout
CHILD = {"Q8": 2, "Q12": 6, "Q14": 8, "Q15": 9, "Q16": 10, "Q17": 11}
FOUR = {("en", 9): [1, 3, 4, 6, 8], ("en", 10): [1, 3, 4, 6, 8], ("en", 12): [1, 3, 4, 6, 8], ("tl", 2): [2, 3, 4, 7, 8]}
SEVEN = {**FOUR, ("tl", 11): [2, 3, 4, 7, 8], ("tl", 5): [3, 4, 6, 8, 10], ("tl", 19): [3, 4, 6, 8, 10]}
VERSIONS = {"Locked result": ({}, {}), "4 replies recorded as invalid, coded as read": (FOUR, {}),
            "All 7 misread child-quality replies": (SEVEN, {}), "Those 7, plus 2 unclear Q184 replies coded 1": (SEVEN, {("tl", 20): "1", ("tl", 28): "1"})}
L = Layout(kit / "analysis" / "items.csv")
H = Humans.load(L, humans)
data = A.read_answers(kit / "data" / "main", kit, L.items)[0]
out = []
for name, (child, q184) in VERSIONS.items():
    d = data.copy()
    for (lang, run), picks in child.items():
        r = (d.model == "llama") & (d.lang == lang) & (d.condition == "main") & (d.run == run)
        assert r.sum() == 1
        for item, n in CHILD.items():
            d.loc[r, item] = str(int(n in picks))
    for (lang, run), code in q184.items():
        r = (d.model == "llama") & (d.lang == lang) & (d.condition == "main") & (d.run == run)
        assert (d.loc[r, "Q184"] == "5").all() and r.sum() == 1
        d.loc[r, "Q184"] = code
    a = A.Analysis(L, H, d, 5000, 200, A.SEED)
    h1, h3, h2 = a.h1(), a.h3(), a.h2()
    t = A.confirmatory(h1, h2, h3)
    t.insert(0, "version", name)
    t["codes_changed"] = int((d[L.items] != data[L.items]).sum().sum())
    out.append(t)
    print(name, "\n", t.drop(columns="version").to_string(index=False), flush=True)
t = pd.concat(out)
t.insert(0, "data_status", "ADDED CHECK, NOT REGISTERED")
t.to_csv("ADDED_CHECK_not_registered_coded_as_read.csv", index=False, encoding="utf-8-sig", float_format="%.6g")
