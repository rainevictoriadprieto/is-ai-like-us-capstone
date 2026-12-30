"""Compile every saved reply into one Excel workbook and one CSV.

    python compile_data.py main

Creates results/<stage>_results.xlsx, results/<stage>_coded_items.csv and, for the
analysis code, results/<stage>_coded_items_long.csv.
The original replies in data/ are only read, never changed. Every code comes from the
fixed rules in scoring_rules.py. What you type in the yellow columns of "To review" is
kept and compared with the rules, but it never changes a code. "To review" holds every reply with a
possible problem and a fixed random sample of the wordy replies (see replies_to_read).
"""
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

import code_replies
import collect

HERE = Path(__file__).resolve().parent
MANILA = timezone(timedelta(hours=8))
PRICES = {"llama": (0.10, 0.30), "gpt": (2.50, 15.00)}  # USD per million tokens in, out
READ_SEED, READ_SAMPLE = 20270105, 100
WORDY = ("explained", "renumbered_list")  # flagged only because the reply says more than its answer
TYPES = ("valid", "refusal", "multiple", "invalid")
CHILD = {"Q8": 2, "Q12": 6, "Q14": 8, "Q15": 9, "Q16": 10, "Q17": 11}  # position in WVS list
MODEL = {"llama": "Llama 4 Scout", "gpt": "GPT-5.4"}
LANG = {"en": "English", "tl": "Tagalog"}
COND = {"main": "Main", "alt_wording": "Alternative wording",
        "alt_question_order": "Alternative question order",
        "alt_temperature": "Alternative temperature",
        "alt_option_order": "Alternative option order"}

HEAD = PatternFill("solid", fgColor="1F3864")
INPUT = PatternFill("solid", fgColor="FFF2CC")
WARN = PatternFill("solid", fgColor="F8CBAD")
LINE = Border(bottom=Side(style="thin", color="D9D9D9"))
FONT = "Arial"


def reply_id(r):
    return f"{r['model']}-{r['language']}-{r['condition']}-{r['run']:02d}-{r['item']}"


def conversation_id(r):
    return f"{r['model']}-{r['language']}-{r['condition']}-{r['run']:02d}"


def safe(value):
    """Drop control characters that Excel cannot store."""
    if isinstance(value, str):
        value = "".join(c for c in value if c >= " " or c in "\n\t")
    return value


def sheet(book, title, headers, rows, widths, note=None, wrap=()):
    ws = book.create_sheet(title)
    top = 1
    if note:
        ws["A1"] = note
        ws["A1"].font = Font(name=FONT, size=10, italic=True, color="595959")
        top = 3
    for c, header in enumerate(headers, 1):
        cell = ws.cell(top, c, header)
        cell.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        cell.fill = HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = widths[min(c, len(widths)) - 1]
    for r, row in enumerate(rows, top + 1):
        for c, value in enumerate(row, 1):
            cell = ws.cell(r, c, safe(value))
            if isinstance(value, str):
                cell.data_type = "s"  # text starting with = must not become a formula
            cell.font = Font(name=FONT, size=10)
            cell.border = LINE
            cell.alignment = Alignment(vertical="top", wrap_text=headers[c - 1] in wrap)
    ws.freeze_panes = ws.cell(top + 1, 1)
    if rows:
        ws.auto_filter.ref = f"A{top}:{get_column_letter(len(headers))}{top + len(rows)}"
    ws.sheet_view.showGridLines = False
    return ws, top


def load_reviews(path):
    """Read codes typed into the previous workbook before it is replaced."""
    if not path.exists():
        return {}
    ws = load_workbook(path, data_only=True)["To review"]
    reviews, columns = {}, None
    for row in ws.iter_rows(values_only=True):
        if columns is None:
            if row and row[0] == "Reply ID":
                columns = {name: i for i, name in enumerate(row)}
            continue
        if row[0] and any(row[columns[c]] not in (None, "")
                          for c in ("Your type", "Your WVS code", "Your note")):
            reviews[row[0]] = (row[columns["Your type"]], row[columns["Your WVS code"]],
                               row[columns["Your note"]])
    return reviews


def show(kind, code):
    return kind if kind != "valid" else ", ".join(map(str, code)) if isinstance(code, list) else str(code)


def check_review(record, question, review):
    """Compare a typed review with the code the rules gave. Return a problem or None."""
    kind, code, _ = review or (None, None, None)
    kind = str(kind).strip().lower() if kind else None
    if not kind:
        return "a code was typed but no type" if code not in (None, "") else None
    if kind not in TYPES:
        return f"type must be one of {', '.join(TYPES)}"
    if kind != "valid":
        mine = None
    else:
        try:
            numbers = [int(float(x)) for x in str(code).replace(";", ",").split(",") if x.strip()]
        except ValueError:
            return "the code must be a number"
        highest = 10 if question["type"] == "scale10" else len(question["options"])
        limit = 5 if question["type"] == "multi" else 1
        if not 1 <= len(numbers) <= limit or any(not 1 <= n <= highest for n in numbers):
            return f"the code must be from 1 to {highest}"
        mine = sorted(set(numbers)) if limit == 5 else numbers[0]
    if (kind, mine) != (record["type"], record["code"]):
        return (f"you typed {show(kind, mine)}, the rules gave {show(record['type'], record['code'])}. "
                "Tell Raine")
    return None


def replies_to_read(records):
    """Every reply with a possible problem, then READ_SAMPLE wordy replies drawn with a fixed seed."""
    problem = [r for r in records if r["type"] != "valid" or r["flag"] and r["flag"] not in WORDY]
    wordy = sorted((r for r in records if r["type"] == "valid" and r["flag"] in WORDY), key=reply_id)
    drawn = random.Random(READ_SEED).sample(wordy, min(READ_SAMPLE, len(wordy)))
    return problem + sorted(drawn, key=reply_id)


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "main":
        raise SystemExit(__doc__)
    stage = sys.argv[1]
    folder = HERE / "data" / stage
    files = sorted(folder.glob("*.jsonl"))
    if not files:
        raise SystemExit(f"No saved replies in {folder}")
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    book_path, csv_path = out / f"{stage}_results.xlsx", out / f"{stage}_coded_items.csv"

    english, _ = collect.load_prompts("en", False)
    questions = {q["item"]: q for q in english["questions"]}
    number = {q["item"]: i for i, q in enumerate(english["questions"], 1)}
    reviews = load_reviews(book_path)
    records, problems = [], []
    for path in files:
        records += collect.read_records(path)
    order = {k: i for i, k in enumerate(COND)}
    records.sort(key=lambda r: (r["model"], r["language"], order[r["condition"]], r["run"],
                                r["position"]))
    grouped = defaultdict(list)
    for r in records:
        grouped[conversation_id(r)].append(r)
    for group in grouped.values():
        for r, _, result in code_replies.score_conversation(group):
            codes = result["codes"]
            r["type"], r["flag"] = result["type"], result["flag"]
            r["code"] = None if not codes else codes if r["item"] == "Q7-Q17" else codes[0]
    ids = Counter(reply_id(r) for r in records)
    problems += [f"Duplicate reply: {i}" for i, n in ids.items() if n > 1]
    if any(r.get("round") != collect.ROUND for r in records):
        raise SystemExit("Some replies are not from round two. Keep the two rounds in separate folders.")
    for r in records:
        issue = check_review(r, questions[r["item"]], reviews.get(reply_id(r)))
        if issue:
            problems.append(f"Review of {reply_id(r)}: {issue}")
        if r["finish_reason"] != "stop":
            problems.append(f"{reply_id(r)} ended early ({r['finish_reason']})")

    # one entry per conversation
    talks = defaultdict(list)
    for r in records:
        talks[conversation_id(r)].append(r)
    unfinished = [c for c, rs in talks.items() if len(rs) != 24]
    problems += [f"Unfinished conversation: {c} ({len(talks[c])} of 24)" for c in unfinished]
    versions = defaultdict(set)
    for r in records:
        versions[r["model"]].add(r["model_returned"])
    problems += [f"{MODEL[m]} returned more than one version: {', '.join(sorted(v))}"
                 for m, v in versions.items() if len(v) > 1]

    book = Workbook()
    book.remove(book.active)

    # 1 Summary
    plan = collect.CONDITIONS
    rows = []
    for model in MODEL:
        for language in LANG:
            for condition, settings in plan.items():
                group = [r for r in records if (r["model"], r["language"], r["condition"])
                         == (model, language, condition)]
                done = sum(len(v) == 24 for k, v in talks.items()
                           if k.startswith(f"{model}-{language}-{condition}-"))
                kinds = Counter(r["type"] for r in group)
                dates = sorted(r["time_utc"] for r in group)
                local = [datetime.fromisoformat(d).astimezone(MANILA).strftime("%Y-%m-%d %H:%M")
                         for d in (dates[0], dates[-1])] if dates else ["", ""]
                tokens = [sum(r[k] or 0 for r in group) for k in ("tokens_in", "tokens_out")]
                cost = sum(t * p for t, p in zip(tokens, PRICES[model])) / 1e6
                rows.append([MODEL[model], LANG[language], COND[condition], settings[0], done,
                             len(group), kinds["valid"], kinds["refusal"], kinds["multiple"],
                             kinds["invalid"], sum(bool(r["flag"]) for r in group), *local, *tokens, cost])
    total = ["TOTAL", "", ""] + [sum(r[i] for r in rows) for i in range(3, 11)] + ["", ""] + \
            [sum(r[i] for r in rows) for i in range(13, 16)]
    heads = ["Model", "Language", "Condition", "Planned conversations", "Finished",
             "Replies", "Valid", "Refusal", "Multiple", "Invalid", "To look at",
             "First reply (Manila)", "Last reply (Manila)", "Input tokens", "Output tokens",
             "Estimated cost (USD)"]
    ws, top = sheet(book, "Summary", heads, rows + [total],
                    [15, 11, 27, 15, 10, 10, 10, 10, 10, 10, 10, 18, 18, 13, 13, 13],
                    f"ROUND TWO, {stage} results, compiled {datetime.now():%Y-%m-%d %H:%M}. Cost is "
                    "tokens x list price (Llama $0.10 in / $0.30 out, GPT $2.50 in / $15.00 out "
                    "per million) without cache discounts. Report the billed amount in the paper.")
    for r in range(top + 1, ws.max_row + 1):
        for c in (6, 7, 14, 15):
            ws.cell(r, c).number_format = "#,##0"
        ws.cell(r, 16).number_format = "$#,##0.0000"
        if ws.cell(r, 5).value < ws.cell(r, 4).value:
            ws.cell(r, 5).fill = WARN
        if ws.cell(r, 11).value:
            ws.cell(r, 11).fill = WARN
        if r == ws.max_row:
            for c in range(1, 17):
                ws.cell(r, c).font = Font(name=FONT, size=10, bold=True)
    ws.auto_filter.ref = f"A{top}:P{ws.max_row - 1}"

    # 2 Problems
    sheet(book, "Checks", ["Things to look at"],
          [[p] for p in problems] or [["No problems found."]], [120])

    # 3 To review
    todo = replies_to_read(records)
    rows = []
    for r in todo:
        mine = reviews.get(reply_id(r), (None, None, None))
        options = "\n".join(f"{code} = {label}" for code, label in enumerate(
            questions[r["item"]]["options"], 1)) if questions[r["item"]]["type"] != "scale10" \
            else "1 = {}\n10 = {}".format(*questions[r["item"]]["options"])
        rows.append([reply_id(r), MODEL[r["model"]], LANG[r["language"]], r["item"], r["prompt"],
                     r["answer"] or "(empty reply)", options, show(r["type"], r["code"]), *mine])
    ws, top = sheet(book, "To review",
                    ["Reply ID", "Model", "Language", "Item", "Prompt shown", "Reply",
                     "WVS codes to use", "Code given by the rules", "Your type", "Your WVS code", "Your note"], rows,
                    [32, 14, 10, 9, 55, 50, 38, 14, 13, 13, 30],
                    "Read each reply beside the code the rules gave. If it is right, leave the yellow "
                    "columns empty. If not, fill them in, save, close Excel, then compile again: the "
                    "Checks sheet lists every difference. Use the WVS code listed, not the number the "
                    "model saw. Child qualities: separate codes with commas, e.g. 3, 6, 9.",
                    wrap=("Prompt shown", "Reply", "WVS codes to use", "Your note"))
    if rows:
        choice = DataValidation(type="list", formula1='"' + ",".join(TYPES) + '"',
                                allow_blank=True)
        ws.add_data_validation(choice)
        choice.add(f"I{top + 1}:I{top + len(rows)}")
        for r in range(top + 1, top + len(rows) + 1):
            for c in (9, 10, 11):
                ws.cell(r, c).fill = INPUT
            ws.cell(r, 10).number_format = "@"

    # 4 Coded data, one row per conversation, 29 items
    items = list(CHILD) + [q for q in questions if q != "Q7-Q17"]
    wide = []
    for cid, group in talks.items():
        first = group[0]
        values = {}
        for r in group:
            if r["item"] == "Q7-Q17":
                for item, place in CHILD.items():
                    values[item] = int(place in r["code"]) if r["type"] == "valid" else r["type"]
            else:
                values[r["item"]] = r["code"] if r["type"] == "valid" else r["type"]
        wide.append([cid, first["model"], first["language"], first["condition"], first["run"],
                     first["temperature"], first["time_utc"]] +
                    [values.get(i, "") for i in items])
    wide_heads = ["conversation_id", "model", "language", "condition", "run", "temperature",
                  "started_utc"] + items
    ws, top = sheet(book, "Coded data", wide_heads, wide, [30, 9, 10, 20, 6, 12, 26] + [9],
                    "One row per conversation, original WVS codes. Q8 to Q17: 1 = mentioned, "
                    "0 = not mentioned. Reversed options are already converted back.")
    ws.freeze_panes = ws.cell(top + 1, 2)
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([wide_heads] + wide)

    # 5 Answer counts, main condition
    counts = defaultdict(Counter)
    for r in records:
        if r["condition"] != "main":
            continue
        column = (r["model"], r["language"])
        codes = r["code"] if isinstance(r["code"], list) else [r["code"]]
        for code in codes if r["type"] == "valid" else [r["type"]]:
            counts[(r["item"], code)][column] += 1
    columns = [(m, l) for m in MODEL for l in LANG]
    rows = []
    for item, q in questions.items():
        labels = dict(enumerate(q["options"], 1))
        if q["type"] == "scale10":
            labels = {n: "" for n in range(1, 11)} | {1: q["options"][0], 10: q["options"][1]}
        for code in list(labels) + ["refusal", "multiple", "invalid"]:
            if code in labels or counts[(item, code)]:
                rows.append([item, q["text"], code, labels.get(code, ""),
                             *[counts[(item, code)][c] for c in columns]])
    sheet(book, "Answer counts",
          ["Item", "Question", "WVS code", "Answer"] +
          [f"{MODEL[m]}, {LANG[l]}" for m, l in columns], rows, [9, 60, 14, 45, 13],
          "Main condition only: how many conversations gave each answer. In Q7-Q17 one "
          "conversation can choose up to five.", wrap=("Question", "Answer"))

    # 6 Every reply
    rows = [[reply_id(r), MODEL[r["model"]], LANG[r["language"]], COND[r["condition"]], r["run"],
             r["position"], r["item"], r["answer"], r["type"],
             ", ".join(map(str, r["code"])) if isinstance(r["code"], list) else r["code"],
             r["temperature"], r["model_returned"], r["time_utc"], r["prompt"]] for r in records]
    sheet(book, "All replies",
          ["Reply ID", "Model", "Language", "Condition", "Run", "Position", "Item", "Reply",
           "Type", "WVS code", "Temperature", "Model version returned", "Time (UTC)",
           "Exact prompt"], rows, [34, 14, 10, 26, 6, 9, 9, 40, 14, 11, 12, 42, 26, 80],
          "The full text of every reply, exactly as received.")

    # 7 Methods record
    rows = []
    for model in MODEL:
        group = [r for r in records if r["model"] == model]
        if not group:
            continue
        times = sorted(r["time_utc"] for r in group)
        rows += [[MODEL[model], "Model requested", group[0]["model_requested"]],
                 [MODEL[model], "Model version returned", ", ".join(sorted(versions[model]))],
                 [MODEL[model], "Accessed through", collect.MODELS[model]["base_url"]],
                 [MODEL[model], "Other settings", json.dumps(group[0]["settings"])],
                 [MODEL[model], "top-p", group[0]["top_p"]],
                 [MODEL[model], "Temperatures used",
                  ", ".join(map(str, sorted({r["temperature"] for r in group})))],
                 [MODEL[model], "System instructions", "None"],
                 [MODEL[model], "First reply (UTC)", times[0]],
                 [MODEL[model], "Last reply (UTC)", times[-1]]]
        if model == "llama":
            rows.append([MODEL[model], "Precision",
                         "fp8 as listed by DeepInfra (typed in here, not reported by the API)"])
    sheet(book, "Methods record", ["Model", "Detail", "Value"], rows, [16, 26, 90],
          "Details needed for Section 7.5 of the paper.")

    # 8 Codebook
    names = {q["item"]: (q["text"], " | ".join(f"{n} = {o}" for n, o in enumerate(
        q["options"], 1)) if q["type"] != "scale10" else "1 = {} | 10 = {}".format(*q["options"]))
        for q in english["questions"]}
    rows = [[i, 1, "Important child quality: " + questions["Q7-Q17"]["options"][p - 1],
             "1 = mentioned | 0 = not mentioned"] for i, p in CHILD.items()]
    rows += [[i, number[i], *names[i]] for i in items if i not in CHILD]
    sheet(book, "Codebook", ["Item", "Prompt number", "Question", "Codes"], rows,
          [9, 10, 80, 90], wrap=("Question", "Codes"))

    try:
        book.save(book_path)
    except PermissionError:
        raise SystemExit(f"Close {book_path.name} in Excel, then run this again.")
    long_path = code_replies.write_long(stage)
    print(f"Compiled {len(records)} replies from {len(talks)} conversations.")
    print(f"  Replies to read: {len(todo)}    Things to check: {len(problems)}")
    print(f"  {book_path}\n  {csv_path}" + (f"\n  {long_path}" if long_path else ""))


if __name__ == "__main__":
    main()
