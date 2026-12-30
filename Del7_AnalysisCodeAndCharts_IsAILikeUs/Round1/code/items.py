"""The 24 prompts and 29 coded items, read from prompts_en.json for the scoring and analysis code."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIND = {"multi": "multi", "single": "options", "scale10": "scale"}
# The six coded child qualities: WVS item -> option number in the first prompt
CHILD_CODED = {"Q8": 2, "Q12": 6, "Q14": 8, "Q15": 9, "Q16": 10, "Q17": 11}


def load():
    english = json.loads((HERE / "prompts_en.json").read_text(encoding="utf-8-sig"))["questions"]
    path = HERE / "prompts_tl.json"
    tagalog = json.loads(path.read_text(encoding="utf-8-sig"))["questions"] if path.exists() else []
    options_tl = {q["item"]: q["options"] for q in tagalog}
    return [{"id": f"P{n:02d}", "wvs": q["item"], "kind": KIND[q["type"]], "en": q["text"],
             "opt_en": q["options"], "opt_tl": options_tl.get(q["item"], q["options"])}
            for n, q in enumerate(english, 1)]


PROMPTS = load()
BY_ITEM = {p["wvs"]: p for p in PROMPTS}
