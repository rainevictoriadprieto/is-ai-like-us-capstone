"""Records approvals and freezes the plan before the main collection.

    python lock_plan.py approve rewordings    Raine approved the 24 reworded English questions and 2 instructions
    python lock_plan.py approve tagalog       the Tagalog text is reviewed, back-translated and approved by Raine
    python lock_plan.py approve rules         Raine approved every rule in the plan
    python lock_plan.py lock plan.md          after the pilot; plan.md is the finished plan, exported as Markdown
    python lock_plan.py check                 confirms that nothing changed since the lock

The pilot needs the first two approvals, so it always covers both languages. The main collection needs the
lock, which fixes the plan, every prompt in both languages, the scoring rules and the analysis code.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPROVALS = {"rewordings": ["prompts_en_alt.json"], "rules": [],
             "tagalog": ["prompts_tl.json", "prompts_tl_alt.json"]}
FROZEN = ["collect.py", "items.py", "code_replies.py", "scoring_rules.py", "prompts_en.json",
          "prompts_en_alt.json", "prompts_tl.json", "prompts_tl_alt.json", "analysis_plan_locked.md"]
PILOT_RUNS = 6  # per language: 3 for each model


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(name):
    path = HERE / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_json(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def digest(name):
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()


def approved(what):
    """True if it was approved and the approved files have not changed since."""
    entry = read_json("approvals.json").get(what)
    return bool(entry) and all((HERE / n).exists() and digest(n) == h for n, h in entry["sha256"].items())


def approve(what):
    for name in APPROVALS[what]:
        if "TODO" in (HERE / name).read_text(encoding="utf-8-sig"):
            raise SystemExit(f"{name} still has TODO entries.")
    if read_json("LOCK.json"):
        raise SystemExit("The plan is already locked.")
    if input(f"Has Raine approved the {what}? Type yes: ").strip().lower() != "yes":
        raise SystemExit("Nothing was recorded.")
    entries = read_json("approvals.json")
    entries[what] = {"recorded_utc": now(), "sha256": {n: digest(n) for n in APPROVALS[what]}}
    write_json("approvals.json", entries)
    print(f"Recorded: {what} approved.")


def analysis_files():
    folder = HERE / "analysis"
    return sorted(p.relative_to(HERE).as_posix() for p in [*folder.rglob("*.py"), *folder.glob("*.csv")])


def finished(stage, language):
    """Finished, real conversations of one stage and language."""
    from code_replies import code_folder
    return len({r["run_id"] for r in code_folder(HERE / "data" / stage)[0] if r["lang"] == language})


def compare(saved, names):
    changed = [n for n in names if not (HERE / n).exists() or digest(n) != saved[n]]
    if changed:
        raise SystemExit("Changed since the lock: " + ", ".join(changed) +
                         "\nPut the locked version back, or ask Raine before going on.")


def check():
    lock = read_json("LOCK.json")
    if not lock:
        raise SystemExit("The plan is not locked yet, so the main collection cannot start.")
    compare(lock["sha256"], list(lock["sha256"]))
    new = set(analysis_files()) - set(lock["sha256"])
    if new:
        raise SystemExit("New analysis files since the lock: " + ", ".join(sorted(new)))


def allow(stage):
    """Called by collect.py before anything is sent to a model."""
    waiting = [w for w in ("rewordings", "tagalog") if not approved(w)]
    if waiting:
        raise SystemExit("Nothing was sent. Not approved yet, or changed since: " + ", ".join(waiting))
    if stage == "main":
        check()


def lock(source):
    waiting = [w for w in APPROVALS if not approved(w)]
    if waiting:
        raise SystemExit("Still waiting for Raine's approval: " + ", ".join(waiting))
    if read_json("LOCK.json"):
        raise SystemExit("Already locked. Keep this lock and report any later change as a dated deviation.")
    if min(finished("pilot", "en"), finished("pilot", "tl")) < PILOT_RUNS:
        raise SystemExit("The 12 pilot conversations, 6 in each language, are not finished.")
    if any((HERE / "data" / "main").glob("*.jsonl")):
        raise SystemExit("Main-study replies already exist, so this would not be a lock before collection.")
    if "analysis/items.csv" not in analysis_files() or len(analysis_files()) < 2:
        raise SystemExit("The final analysis code is not in the analysis folder yet.")
    text = Path(source).read_text(encoding="utf-8-sig")
    unfinished = re.findall(r"[^\n]*(?:TO FILL|Proposed)[^\n]*", text)
    if unfinished:
        raise SystemExit("The plan still has open items: " + "; ".join(unfinished)[:1500])
    (HERE / "analysis_plan_locked.md").write_text(text, encoding="utf-8")
    write_json("LOCK.json", {"locked_utc": now(), "approvals": read_json("approvals.json"),
                             "sha256": {n: digest(n) for n in FROZEN + analysis_files()}})
    print("Locked. Register analysis_plan_locked.md and LOCK.json before collecting.")


def main():
    args = sys.argv[1:]
    if args == ["check"]:
        check()
        print("The lock is intact.")
    elif len(args) == 2 and args[0] == "approve" and args[1] in APPROVALS:
        approve(args[1])
    elif len(args) == 2 and args[0] == "lock":
        lock(args[1])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
