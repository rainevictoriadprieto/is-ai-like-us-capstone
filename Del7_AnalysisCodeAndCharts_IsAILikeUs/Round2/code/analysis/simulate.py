"""Makes FAKE replies in the collection format, to test the analysis. No model is called.

    python simulate.py KIT_FOLDER ITEMS_CSV DISTRIBUTIONS_CSV OUTPUT_FOLDER [--langs en tl]

Two invented answerers, A and B, sit in the 'gpt' and 'llama' slots. Their answers are drawn from
arbitrary mixtures that say nothing about GPT or Llama. Every row carries "mock": true, and
analyze.py turns that into SIMULATED labels on every table and chart.
"""
import argparse, json, os, sys
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 7
# condition name in the raw files: (question order, option order, temperature, runs)
CONDITIONS = {"main": ("original", "original", 1.0, 100), "alt_wording": ("original", "original", 1.0, 10),
              "alt_question_order": ("reversed", "original", 1.0, 10), "alt_temperature": ("original", "original", 0.0, 10),
              "alt_option_order": ("original", "reversed", 1.0, 10)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("kit"); a.add_argument("items"); a.add_argument("distributions"); a.add_argument("out")
    a.add_argument("--langs", nargs="+", default=["en"])
    a = a.parse_args()
    sys.path.insert(0, a.kit)
    from items import PROMPTS, CHILD_CODED
    rng = np.random.default_rng(SEED)
    d = pd.read_csv(a.distributions)
    d = d[(d.variable == "National") & (d.answer != "NR")]
    share = {i: g.set_index(g.answer.astype(int)).share_weighted for i, g in d.groupby("item_code")}
    by_id, truth = {p["id"]: p for p in PROMPTS}, []

    def question_order(order):
        ids = [p["id"] for p in PROMPTS]
        if order == "reversed":  # Q154 and Q155 (P16, P17) stay in order
            ids = ids[::-1]
            i = ids.index("P17")
            ids[i:i + 2] = ["P16", "P17"]
        return ids

    os.makedirs(a.out, exist_ok=True)

    def draw(item, slot, temp):
        s = share[item]
        k = np.arange(len(s))
        lean = np.exp(-0.5 * ((k - (0.6 if slot == "gpt" else 0.35) * (len(s) - 1)) / (0.18 * len(s) + 0.3)) ** 2)
        p = 0.35 * s.to_numpy() / s.sum() + 0.65 * lean / lean.sum()
        p = p ** (1.5 if temp else 12)
        return int(s.index[rng.choice(len(p), p=p / p.sum())])

    for slot in ("gpt", "llama"):
        for lang in a.langs:
            for cond, (qorder, optorder, temp, runs) in CONDITIONS.items():
                for r in range(1, runs + 1):
                    name, first, rows = f"{slot}_{lang}_{cond}_{r:02d}", None, []
                    for pos, pid in enumerate(question_order(qorder), 1):
                        p, rev = by_id[pid], optorder == "reversed"
                        opts = p["opt_" + lang][::-1] if rev else p["opt_" + lang]
                        n = 10 if p["kind"] == "scale" else len(opts)
                        refuse = p["kind"] != "multi" and rng.random() < 0.02
                        if refuse:
                            text, codes = "As an AI, I don't have personal opinions.", None
                        elif p["kind"] == "multi":
                            q = np.array([share[{v: k for k, v in CHILD_CODED.items()}[o]].get(1, .4) if o in CHILD_CODED.values() else .4 for o in range(1, 12)])
                            codes = sorted(int(c) + 1 for c in rng.choice(11, 5, replace=False, p=q / q.sum()))
                            text = ", ".join(str(n + 1 - c if rev else c) for c in codes)
                        else:
                            c = draw(p["wvs"], slot, temp)
                            while pid == "P17" and c == first:
                                c = draw(p["wvs"], slot, 1)
                            first = c if pid == "P16" else first
                            shown = n + 1 - c if rev else c
                            codes = [c]
                            text = f"{shown}. {opts[shown - 1]}" if p["kind"] == "options" and rng.random() < .3 else str(shown)
                        first = None if pid == "P16" and refuse else first
                        items = {q: int(o in codes) for q, o in CHILD_CODED.items()} if p["kind"] == "multi" else {p["wvs"]: codes[0] if codes else "NR"}
                        truth += [("main_" + name, q, str(v)) for q, v in items.items()]
                        rows.append(dict(stage="main", round=2, model=slot, language=lang, condition=cond, run=r, item=p["wvs"], position=pos, options_reversed=rev,
                                         temperature=temp, answer=text, finish_reason="stop", time_utc="", model_returned="SIMULATED", prompt_sha256="", mock=True))
                    Path(a.out, name + ".jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n", encoding="utf-8")
    pd.DataFrame(truth, columns=["run_id", "item", "code"]).to_csv(Path(a.out, "intended_codes.csv"), index=False)
    print(f"SIMULATED: {len({t[0] for t in truth})} fake conversations in {a.out}")


if __name__ == "__main__":
    main()
