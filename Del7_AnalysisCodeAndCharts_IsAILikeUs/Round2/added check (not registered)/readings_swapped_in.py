"""ADDED CHECK, NOT REGISTERED (written 2026-12-29, after round two's results were seen).

Reruns round two's locked analysis with the two replies that the researcher read differently from the program:
  llama English main 88, Q42: the program recorded multiple, the researcher read option 2.
  llama Tagalog main 07, child qualities: the program recorded invalid, the researcher read 3, 4, 6, 8, 10.
The recorded codes and registered results stay the main ones. The codes are replaced in memory only.

    python readings_swapped_in.py KIT_FOLDER RESPONDENTS_CSV
"""
import sys
from pathlib import Path
import pandas as pd
kit, humans = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path[:0] = [str(kit / "analysis"), str(kit)]
import analyze as A
from core import Humans, Layout
CHILD = {"Q8": 2, "Q12": 6, "Q14": 8, "Q15": 9, "Q16": 10, "Q17": 11}
L = Layout(kit / "analysis" / "items.csv")
H = Humans.load(L, humans)
data = A.read_answers(kit / "data" / "main", kit, L.items)[0]
new = data.copy()


def swap(lang, run, codes):
    r = (new.model == "llama") & (new.lang == lang) & (new.condition == "main") & (new.run == run)
    assert r.sum() == 1 and all((new.loc[r, k] == "NR").all() for k in codes)
    for k, v in codes.items():
        new.loc[r, k] = v


swap("en", 88, {"Q42": "2"})
swap("tl", 7, {k: str(int(n in (3, 4, 6, 8, 10))) for k, n in CHILD.items()})
out = []
for name, d in (("Registered result", data), ("Researcher's two readings swapped in", new)):
    a = A.Analysis(L, H, d, 5000, 200, A.SEED)
    h1, h3, h2 = a.h1(), a.h3(), a.h2()
    t = A.confirmatory(h1, h2, h3)
    t.insert(0, "version", name)
    t["codes_changed"] = int((d[L.items] != data[L.items]).sum().sum())
    out.append(t)
    print(name, "\n", t.drop(columns="version").to_string(index=False))
    print("with partly equivalent items, Llama English score:", round(a.model_score("llama", spec="with_partly")[1], 5), flush=True)
t = pd.concat(out)
t.insert(0, "data_status", "ADDED CHECK, NOT REGISTERED")
t.to_csv("ADDED_CHECK_not_registered_readings_swapped_in.csv", index=False, encoding="utf-8-sig", float_format="%.6g")
