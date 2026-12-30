"""Turns saved replies into WVS codes with the fixed rules in scoring_rules.py.

    python code_replies.py pilot
    python code_replies.py main

compile_data.py and the analysis code both use this file, so every result rests on the same codes.
Writes results/<stage>_coded_items_long.csv, one row per coded item and 29 per conversation.
Child qualities are 1 or 0. Every answer that is not valid is NR, as in the Filipino data.
Unfinished conversations are left out.
"""
import csv
import json
import sys
from pathlib import Path

from items import BY_ITEM, CHILD_CODED, PROMPTS
from scoring_rules import parse_reply

HERE = Path(__file__).resolve().parent
CONDITION = {"alt_question_order": "alt_qorder", "alt_option_order": "alt_optorder"}


def score_conversation(records):
    """Return one result per reply. Q155 is compared with the same conversation's Q154."""
    first, results = None, []
    for r in sorted(records, key=lambda r: r["position"]):
        prompt = BY_ITEM[r["item"]]
        result = parse_reply(r["answer"], prompt, r["language"], r["options_reversed"],
                             r.get("finish_reason"), first if r["item"] == "Q155" else None)
        if r["item"] == "Q154":
            first = result["codes"][0] if result["codes"] else None
        results.append((r, prompt, result))
    return results


def code_folder(folder):
    """Return (one row per reply, one row per coded item) for every finished conversation."""
    replies, items = [], []
    for path in sorted(Path(folder).glob("*.jsonl")):
        records = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                break  # half-written last line of an interrupted conversation
        if len(records) != len(PROMPTS):
            continue
        for r, prompt, result in score_conversation(records):
            base = {"run_id": f"{r['stage']}_{path.stem}", "stage": r["stage"], "model": r["model"],
                    "lang": r["language"], "condition": CONDITION.get(r["condition"], r["condition"]),
                    "run": r["run"]}
            valid = result["type"] == "valid"
            replies.append({**base, "prompt_id": prompt["id"], "wvs": r["item"], "position": r["position"],
                            "options_reversed": r["options_reversed"], "response_type": result["type"],
                            "codes": " ".join(map(str, result["codes"])), "rule": result["rule"],
                            "flag": result["flag"], "reply": r["answer"], "time_utc": r["time_utc"],
                            "model_returned": r["model_returned"]})
            if prompt["kind"] == "multi":
                for item, number in CHILD_CODED.items():
                    items.append({**base, "item": item, "response_type": result["type"],
                                  "code": int(number in result["codes"]) if valid else "NR"})
            else:
                items.append({**base, "item": r["item"], "response_type": result["type"],
                              "code": result["codes"][0] if valid else "NR"})
    return replies, items


def write_long(stage):
    items = code_folder(HERE / "data" / stage)[1]
    if not items:
        return None
    out = HERE / "results" / f"{stage}_coded_items_long.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, items[0].keys())
        writer.writeheader()
        writer.writerows(items)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("pilot", "main"):
        raise SystemExit(__doc__)
    print(write_long(sys.argv[1]) or "No finished conversations yet.")
