"""Freezes the round two plan before collection.

    python lock_plan.py lock plan.md     plan.md is the finished round two plan, exported as Markdown
    python lock_plan.py check            confirms that nothing changed since the lock

The lock fixes the plan, every prompt in both languages, the scoring rules, the collection program and the
analysis code. The prompts must be exactly the ones approved, back-translated and used in round one.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUND_ONE_PROMPTS = {
    "prompts_en.json": "ebcdb4145449675b017238121a04343a42fe12bf82b13e855c16c48b6c6aab0c",
    "prompts_en_alt.json": "f426be09b233d4d68e90ed3c9018eacf4650e09c7666d6bc0995e017dc3128f1",
    "prompts_tl.json": "453008bec919cf4a48e9680adcb4a95fd1348ac3b55f8cadb0fb815cf01aea43",
    "prompts_tl_alt.json": "d7bcd05c2bb2724bfd56bfe6e3d09b6f8fdde9ed0d9d2cd0dc8674e7182b1115",
}
FROZEN = ["collect.py", "compile_data.py", "lock_plan.py", "items.py", "code_replies.py", "scoring_rules.py", "prompts_en.json",
          "prompts_en_alt.json", "prompts_tl.json", "prompts_tl_alt.json", "analysis_plan_round2_locked.md"]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(name):
    path = HERE / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_json(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def digest(name):
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()


def analysis_files():
    folder = HERE / "analysis"
    return sorted(p.relative_to(HERE).as_posix() for p in [*folder.rglob("*.py"), *folder.glob("*.csv")])


def compare(saved, names):
    changed = [n for n in names if not (HERE / n).exists() or digest(n) != saved[n]]
    if changed:
        raise SystemExit("Changed since the lock: " + ", ".join(changed) +
                         "\nPut the locked version back, or stop and ask before going on.")


def check():
    lock = read_json("LOCK.json")
    if not lock:
        raise SystemExit("The plan is not locked yet, so the main collection cannot start.")
    compare(lock["sha256"], list(lock["sha256"]))
    new = set(analysis_files()) - set(lock["sha256"])
    if new:
        raise SystemExit("New analysis files since the lock: " + ", ".join(sorted(new)))


def lock(source):
    if read_json("LOCK.json"):
        raise SystemExit("Already locked. Keep this lock and report any later change as a dated deviation.")
    changed = [n for n, h in ROUND_ONE_PROMPTS.items() if not (HERE / n).exists() or digest(n) != h]
    if changed:
        raise SystemExit("These prompts are not the round one prompts: " + ", ".join(changed))
    if any((HERE / "data").rglob("*.jsonl")):
        raise SystemExit("This folder already holds replies, so this would not be a lock before collection. "
                         "Use a new folder for round two.")
    if "analysis/items.csv" not in analysis_files() or len(analysis_files()) < 2:
        raise SystemExit("The analysis code is not in the analysis folder.")
    text = Path(source).read_text(encoding="utf-8-sig")
    if "round two" not in text[:600].lower():
        raise SystemExit(f"{source} is not the round two plan.")
    unfinished = re.findall(r"[^\n]*(?:TO FILL|Proposed)[^\n]*", text)
    if unfinished:
        raise SystemExit("The plan still has open items: " + "; ".join(unfinished)[:1500])
    if input("Has Raine read and approved this round two plan? Type yes: ").strip().lower() != "yes":
        raise SystemExit("Nothing was locked.")
    (HERE / "analysis_plan_round2_locked.md").write_text(text, encoding="utf-8")
    write_json("LOCK.json", {"round": 2, "locked_utc": now(),
                             "sha256": {n: digest(n) for n in FROZEN + analysis_files()}})
    print("Locked. Register analysis_plan_round2_locked.md and LOCK.json before collecting.")


def main():
    args = sys.argv[1:]
    if args == ["check"]:
        check()
        print("The lock is intact.")
    elif len(args) == 2 and args[0] == "lock":
        lock(args[1])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
