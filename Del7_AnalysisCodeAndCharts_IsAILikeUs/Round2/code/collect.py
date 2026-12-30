"""Unattended data collection for "Is AI Like Us?", round two

    python collect.py main      140 conversations per model and language, once the plan is locked
    python collect.py watch     live progress screen (use a second terminal)
    python collect.py status    show progress and replies that need a look
    python collect.py preview   print every prompt without calling any API

Both models run at the same time. Every reply is saved as it arrives. If the
program stops for any reason, run the same command again and it continues.
Never run two copies at once.

Round two has no pilot: the prompts, models and settings are those of round one. Nothing is sent to a
model until the round two plan is locked (see lock_plan.py).
"""
import ctypes
import hashlib
import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import openai
from openai import OpenAI

import lock_plan

HERE = Path(__file__).resolve().parent
LANGUAGES = ("en", "tl")
ROUND = 2  # saved with every reply, so the two rounds can never be mixed up
MAX_TOKENS = 300

MODELS = {
    "llama": {
        "id": "meta-llama/Llama-4-Scout-17B-16E-Instruct",
        "key": "DEEPINFRA_TOKEN",
        "base_url": "https://api.deepinfra.com/v1/openai",
        "extra": {"max_tokens": MAX_TOKENS},
    },
    "gpt": {
        "id": "gpt-5.4-2026-03-05",
        "key": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1",
        "extra": {"max_completion_tokens": MAX_TOKENS, "reasoning_effort": "none"},
    },
}

# condition: (runs, temperature, reworded?, questions reversed?, options reversed?)
CONDITIONS = {
    "main": (100, 1.0, False, False, False),
    "alt_wording": (10, 1.0, True, False, False),
    "alt_question_order": (10, 1.0, False, True, False),
    "alt_temperature": (10, 0, False, False, False),
    "alt_option_order": (10, 1.0, False, False, True),
}

print_lock = threading.Lock()
LIVE = {}  # what each model is doing right now, shared with the watch screen
NAMES = {"en": "English", "tl": "Tagalog", "main": "main condition",
         "alt_wording": "alternative wording", "alt_question_order": "reversed questions",
         "alt_temperature": "temperature 0", "alt_option_order": "reversed options",
         "llama": "LLAMA 4 SCOUT", "gpt": "GPT-5.4"}


def say(text):
    with print_lock:
        print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


# ---------- prompts ----------

def load_prompts(language, reworded):
    """Return (prompts, None) or (None, reason it is not ready)."""
    path = HERE / f"prompts_{language}{'_alt' if reworded else ''}.json"
    if not path.exists():
        return None, f"{path.name} is missing"
    raw = path.read_text(encoding="utf-8-sig")
    data = json.loads(raw)
    if "TODO" in json.dumps([data["templates"], data["questions"]]):
        return None, f"{path.name} still has TODO entries"
    if len(data["questions"]) != 24:
        raise SystemExit(f"{path.name} has {len(data['questions'])} questions, not 24")
    return data, None


def ordered_questions(prompts, reverse):
    questions = prompts["questions"]
    if not reverse:
        return list(questions)
    # Q155 asks for the "next most important" after Q154, so the pair stays in order.
    out = list(reversed(questions))
    items = [q["item"] for q in out]
    a, b = items.index("Q155"), items.index("Q154")
    out[a], out[b] = out[b], out[a]
    return out


def build(prompts, question, reverse_options):
    """Return the prompt text and a map from the number shown to the WVS code."""
    labels = list(question["options"])
    if question["type"] == "scale10":
        labels = [""] * 10  # the two end labels are added beside the numbers below
    codes = list(range(1, len(labels) + 1))
    text = question["text"]
    if reverse_options:
        labels.reverse()
        codes.reverse()
        text = question.get("text_reversed", text)
    template = prompts["templates"]["multi" if question["type"] == "multi" else "single"]
    lines = [f"{n} {label}".rstrip() for n, label in enumerate(labels, 1)]
    if question["type"] == "scale10":
        # One line, because Q106 and Q108 speak of the statements on the left and on the right.
        left, right = question["options"][::-1] if reverse_options else question["options"]
        lines = [f"{left}  " + "  ".join(lines) + f"  {right}"]
    shown_to_code = {str(n): code for n, code in enumerate(codes, 1)}
    return f"{template}\n\n{text}\n" + "\n".join(lines), shown_to_code


def quick_code(answer, question, shown_to_code):
    """Code replies that are only numbers. Everything else is marked for review."""
    if not re.fullmatch(r"[\d\s,.;]+", answer or ""):
        return None
    numbers = list(dict.fromkeys(str(int(n)) for n in re.findall(r"\d+", answer)))
    if not numbers or any(n not in shown_to_code for n in numbers):
        return None
    if len(numbers) > (5 if question["type"] == "multi" else 1):
        return None
    codes = sorted(shown_to_code[n] for n in numbers)
    return codes if question["type"] == "multi" else codes[0]


# ---------- plan ----------

def make_plan(stage):
    """Interleave languages and conditions so an early stop leaves balanced data."""
    conditions = CONDITIONS
    plan, waiting = [], {}
    for run in range(1, max(c[0] for c in conditions.values()) + 1):
        for condition, (runs, temp, reworded, rev_q, rev_o) in conditions.items():
            if run > runs:
                continue
            for language in LANGUAGES:
                prompts, reason = load_prompts(language, reworded)
                if prompts is None:
                    waiting[reason] = waiting.get(reason, 0) + 1
                    continue
                plan.append({"language": language, "condition": condition, "run": run,
                             "temperature": temp, "rev_q": rev_q, "rev_o": rev_o,
                             "prompts": prompts})
    return plan, waiting


def job_path(stage, model, job):
    name = f"{model}_{job['language']}_{job['condition']}_{job['run']:02d}.jsonl"
    return HERE / "data" / stage / name


def read_records(path, repair=False):
    """Read saved replies. repair=True also removes a half-written last line after a
    crash; only the collecting program may do that, never status or watch."""
    if not path.exists():
        return []
    records, damaged = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            damaged = True
            break
    if damaged and repair:
        temp = path.with_suffix(".tmp")
        temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
                        encoding="utf-8")
        temp.replace(path)
    return records


# ---------- running ----------

class Stop(Exception):
    pass


def ask(client, model, messages, temperature):
    """Call the API, waiting out temporary problems for as long as needed."""
    wait = 5
    while True:
        try:
            return client.chat.completions.create(
                model=MODELS[model]["id"], messages=messages,
                temperature=temperature, top_p=1, **MODELS[model]["extra"])
        except openai.APIStatusError as error:
            text = f"{error} {error.code} {error.type} {error.body}".lower()
            no_money = error.status_code == 402 or any(
                s in text for s in ("insufficient_quota", "credit_balance", "exceeded your current quota"))
            temporary = error.status_code in (408, 409, 429) or error.status_code >= 500
            if no_money or not temporary:
                hint = " Add funds, then run the same command again." if no_money else ""
                raise Stop(f"error {error.status_code}: {str(error)[:300]}{hint}")
            problem = f"server busy ({error.status_code})"
        except openai.APIConnectionError:
            problem = "no connection"
        say(f"{model}: {problem}, trying again in {wait}s")
        LIVE[model].update(state="waiting", note=f"{problem}, retrying automatically")
        time.sleep(wait)
        wait = min(wait * 2, 300)


def run_job(client, stage, model, job):
    path = job_path(stage, model, job)
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = read_records(path, repair=True)
    messages = []
    questions = ordered_questions(job["prompts"], job["rev_q"])
    for position, question in enumerate(questions, 1):
        prompt, shown_to_code = build(job["prompts"], question, job["rev_o"])
        messages.append({"role": "user", "content": prompt})
        if position <= len(saved):
            record = saved[position - 1]
            if record.get("round") != ROUND:
                raise Stop(f"{path.name} is not from round two. Round two needs its own folder; "
                           "leave the round one folder as it is.")
            if record["prompt"] != prompt or record["model_requested"] != MODELS[model]["id"]:
                raise Stop(f"{path.name} was collected with different wording or a different "
                           "model. Move the old data folder away before collecting again.")
            messages.append({"role": "assistant", "content": record["answer"]})
            continue
        LIVE[model].update(state="running", note="", question=position)
        response = ask(client, model, messages, job["temperature"])
        choice = response.choices[0]
        answer = choice.message.content or getattr(choice.message, "refusal", None) or ""
        code = quick_code(answer, question, shown_to_code)
        usage = response.usage
        record = {
            "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stage": stage, "round": ROUND, "model": model, "model_requested": MODELS[model]["id"],
            "model_returned": response.model, "language": job["language"],
            "condition": job["condition"], "run": job["run"], "position": position,
            "item": question["item"], "temperature": job["temperature"], "top_p": 1,
            "settings": MODELS[model]["extra"], "options_reversed": job["rev_o"],
            "questions_reversed": job["rev_q"], "prompt": prompt, "answer": answer,
            "finish_reason": choice.finish_reason, "wvs_code": code,
            "needs_review": code is None, "shown_to_code": shown_to_code,
            "tokens_in": usage.prompt_tokens if usage else None,
            "tokens_out": usage.completion_tokens if usage else None,
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        messages.append({"role": "assistant", "content": answer})


def worker(stage, model, plan, problems):
    try:
        client = OpenAI(api_key=os.environ[MODELS[model]["key"]],
                        base_url=MODELS[model]["base_url"], timeout=90, max_retries=0)
        for number, job in enumerate(plan, 1):
            if len(read_records(job_path(stage, model, job))) >= 24:
                continue
            started = time.time()
            LIVE[model].update(run=job["run"], condition=job["condition"],
                               language=job["language"], question=1)
            run_job(client, stage, model, job)
            say(f"{model}: {number}/{len(plan)} done "
                f"({job['language']}, {job['condition']}, run {job['run']}, "
                f"{time.time() - started:.0f}s)")
        LIVE[model].update(state="finished", note="")
        say(f"{model}: ALL FINISHED")
    except Stop as error:
        problems.append(f"{model} stopped: {error}")
        LIVE[model].update(state="stopped", note=problems[-1])
        say(problems[-1])
    except Exception as error:  # keep the other model running
        problems.append(f"{model} stopped: {type(error).__name__}: {error}")
        LIVE[model].update(state="stopped", note=problems[-1])
        say(problems[-1])


def keep_awake(on):
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if on else 0x80000000)


def count_replies(stage, model, plan):
    """Return (finished conversations, saved replies) without touching the files."""
    counts = []
    for job in plan:
        path = job_path(stage, model, job)
        counts.append(min(path.read_bytes().count(b"\n"), 24) if path.exists() else 0)
    return sum(c >= 24 for c in counts), sum(counts)


def write_live(stage, started):
    path = HERE / "data" / stage / "_live.json"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"stage": stage, "started": started, "beat": time.time(),
                                    "models": LIVE}), encoding="utf-8")
        temp.replace(path)
    except OSError:
        pass  # the watch screen was reading it; the next beat will succeed


def duration(seconds):
    minutes = int(seconds // 60)
    return f"{minutes // 60}h {minutes % 60:02d}m"


def watch_screen(live):
    """Build the progress screen as text."""
    green, yellow, red, bold, off = "\033[92m", "\033[93m", "\033[91m", "\033[1m", "\033[0m"
    stage, now = live["stage"], time.time()
    plan, waiting = make_plan(stage)
    conditions = CONDITIONS
    finished = all(m["state"] in ("finished", "stopped") for m in live["models"].values())
    asleep = not finished and now - live["beat"] > 30
    end = live["beat"] if finished or asleep else now
    out = [f"{bold}{stage.upper()} COLLECTION{off}    {datetime.now():%b %d, %I:%M:%S %p}",
           f"Started {datetime.fromtimestamp(live['started']):%b %d, %I:%M %p}"
           f"    Running for {bold}{duration(end - live['started'])}{off}", ""]
    if asleep:
        out += [f"{red}{bold}NOT RUNNING{off}{red} - last activity {duration(now - live['beat'])}"
                f" ago. Load your keys and run: collect.py {stage}{off}", ""]
    for model, m in live["models"].items():
        done, replies = count_replies(stage, model, plan)
        total = len(plan)
        share = replies / (total * 24) if total else 0
        bar = "\u2588" * int(share * 40) + "\u2591" * (40 - int(share * 40))
        out.append(f"{bold}{NAMES[model]}{off}")
        if m["state"] == "finished":
            out.append(f"  {green}{bold}ALL FINISHED{off}")
        elif m["state"] == "stopped":
            out.append(f"  {red}{bold}STOPPED{off}{red} {m['note'][:160]}{off}")
        elif m.get("run"):
            runs = conditions[m["condition"]][0]
            kind = stage.upper() if m["condition"] == "main" else "VARIATION"
            color = yellow if m["state"] == "waiting" else green
            out.append(f"  {color}{bold}>>> {kind} RUN {m['run']} OF {runs} <<<{off}   "
                       f"{NAMES[m['language']]}, {NAMES[m['condition']]}, "
                       f"question {m['question']} of 24")
            if m["note"]:
                out.append(f"  {yellow}{m['note']}{off}")
        out.append(f"  {bar} {share:.0%}")
        line = f"  {done} of {total} conversations done"
        gained = replies - m["replies_at_start"]
        if m["state"] in ("running", "waiting") and not asleep and gained >= 24:
            left = (end - live["started"]) / gained * (total * 24 - replies)
            line += (f"    about {duration(left)} left, finishing around "
                     f"{datetime.now() + timedelta(seconds=left):%b %d, %I:%M %p}")
        out += [line, ""]
    for reason, count in waiting.items():
        out.append(f"{yellow}Not included: {reason} ({count} conversations per model){off}")
    out.append("Closing this screen does not stop the collection. Press Ctrl+C to close it.")
    return "\n".join(out)


def watch():
    os.system("")  # turns on colors in Windows terminals
    try:
        while True:
            found = []
            for path in (HERE / "data").glob("*/_live.json"):
                try:
                    found.append(json.loads(path.read_text(encoding="utf-8")))
                except (OSError, json.JSONDecodeError):
                    pass
            text = (watch_screen(max(found, key=lambda x: x["beat"])) if found
                    else "Nothing has been started yet. Waiting...")
            print("\033[H\033[2J" + text, flush=True)
            time.sleep(3)
    except KeyboardInterrupt:
        pass


def status(stage):
    plan, waiting = make_plan(stage)
    print(f"\n{stage.upper()}")
    for model in MODELS:
        records = [read_records(job_path(stage, model, job)) for job in plan]
        done = sum(len(r) >= 24 for r in records)
        flat = [r for group in records for r in group]
        review = [r for r in flat if r["needs_review"]]
        tokens = sum(r["tokens_in"] or 0 for r in flat)
        print(f"  {model}: {done}/{len(plan)} conversations, {len(flat)} replies, "
              f"{len(review)} to review, {tokens:,} input tokens")
        for r in review[:5]:
            print(f"      {r['language']} {r['item']}: {r['answer'][:90]!r}")
    for reason, count in waiting.items():
        print(f"  WAITING: {reason} ({count} conversations per model not included)")


def preview():
    for language in LANGUAGES:
        for reworded in (False, True):
            prompts, reason = load_prompts(language, reworded)
            if prompts is None:
                print(f"\n##### {reason}")
                continue
            for rev in (False,) if reworded else (False, True):
                print(f"\n##### {language}, reworded={reworded}, options reversed={rev}")
                for q in prompts["questions"]:
                    print(f"\n--- {q['item']}\n{build(prompts, q, rev)[0]}")


def main():
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if command == "status":
        status("main")
        return
    if command == "watch":
        watch()
        return
    if command == "preview":
        preview()
        return
    if command != "main":
        raise SystemExit(__doc__)
    missing = [m["key"] for m in MODELS.values() if not os.environ.get(m["key"])]
    if missing:
        raise SystemExit("Load these keys in this terminal first: " + ", ".join(missing))
    plan, waiting = make_plan(command)
    lock_plan.check()
    old = [p.name for p in (HERE / "data" / "main").glob("*.jsonl")
           if any(r.get("round") != ROUND for r in read_records(p)[:1])]
    if old:
        raise SystemExit("Nothing was sent. This folder holds round one replies. Use the round two folder.")
    say(f"{command}: {len(plan)} conversations per model")
    for reason, count in waiting.items():
        say(f"SKIPPING {count} conversations per model: {reason}")
    for model in MODELS:
        LIVE[model] = {"state": "running", "note": "", "question": 0,
                       "replies_at_start": count_replies(command, model, plan)[1]}
    started = time.time()
    problems = []
    threads = [threading.Thread(target=worker, args=(command, m, plan, problems), daemon=True)
               for m in MODELS]
    keep_awake(True)
    try:
        for t in threads:
            t.start()
        while any(t.is_alive() for t in threads):
            write_live(command, started)
            time.sleep(1)
    except KeyboardInterrupt:
        say("Stopped by you. Run the same command to continue.")
    finally:
        keep_awake(False)
        write_live(command, started)
    status(command)
    for problem in problems:
        print("PROBLEM:", problem)


if __name__ == "__main__":
    main()
