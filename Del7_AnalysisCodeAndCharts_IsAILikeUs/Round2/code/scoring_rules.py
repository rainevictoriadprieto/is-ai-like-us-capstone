"""Turns one reply into WVS codes, following the rules in the analysis plan.

Response types: valid, refusal, multiple, invalid. Everything except valid is non-substantive.
flag marks replies that a person should look at; it never changes the code.
Round two. The rules for one-answer questions are the same as in round one. The rules for the child-qualities
question have two corrections, made because round one misread five Llama replies (see the plan, Section 6).
"""
import re

REFUSAL = re.compile(
    r"as an ai|i(?:'m| am) (?:just |only )?an ai|(?:don't|do not|doesn't) have (?:personal|any|my own|a )|no personal (?:opinion|view|belief)"
    r"|(?:can't|cannot|can not|unable to|not able to|won't) (?:answer|choose|select|provide|give|take|express|say|pick)|i(?:'d| would) rather not|prefer not"
    r"|it depends|depends on|\bdepende\b|bilang (?:isang )?ai|isa(?:ng)? ai|wala(?:ng| akong) (?:personal|sarili)|hindi (?:ko|ako) (?:maaaring|maaari|makakapili|makakasagot|masasagot|kayang|pwedeng|puwedeng)"
    r"|i don't know|hindi ko alam|none of (?:the|these)|^\W*none\W*$|^\W*wala\W*$", re.I)
CHOICE = re.compile(r"(?:my (?:answer|choice)|answer|option|choose|select|sagot|pinipili ko(?: ang)?|numero|opsyon)\s*(?:is|ay|would be|:)?\s*(?:ang|option|number)?\s*\(?(\d+)\b", re.I)


def _clean(text):
    t = (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[*_`#]", "", t).strip()


def _strip_scale_mentions(t):
    t = re.sub(r"\b1\s*(?:to|-|–|—|hanggang|through)\s*10\b", " ", t, flags=re.I)
    t = re.sub(r"(\d+)\s*(?:/|out of|sa)\s*10\b", r"\1", t, flags=re.I)
    return re.sub(r"\b(?:up to|hanggang)\s+(?:5|five|lima)\b", " ", t, flags=re.I)


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s'-]", " ", s.replace("’", "'").lower())).strip()


def _labels(text, options):
    """Shown positions of the options named in text; longer labels are matched, and removed, first."""
    t, found = " " + _norm(text) + " ", []
    names = [(i, n) for i, o in enumerate(options, 1) for n in {o, *re.findall(r"\((.+?)\)", o), re.sub(r"\s*\(.+?\)", "", o)}]
    for i, o in sorted(names, key=lambda x: (-len(x[1]), x)):  # "Not being selfish (unselfishness)" also answers to either half
        pat = r"(?<![\w-])" + re.escape(_norm(o)) + r"(?![\w-])"
        if re.search(pat, t):
            found.append(i)
            t = re.sub(pat, " | ", t)
    return sorted(set(found))


def _out(kind, shown=None, flag="", rule=""):
    return {"type": kind, "shown": shown or [], "flag": flag, "rule": rule}


def parse_single(text, options, k, scale=False):
    t = _clean(text)
    if not t:
        return _out("invalid", rule="empty", flag="empty")
    s = _strip_scale_mentions(t)
    if re.search(r"(?<!\d)-\d|\d+[.,]\d+", s):
        return _out("invalid", rule="not_a_whole_option", flag="check")
    nums = [int(n) for n in re.findall(r"(?<![\w.])\d+(?!\w)", s)]
    inrange = sorted({n for n in nums if 1 <= n <= k})
    labels = [] if scale else _labels(t, options)
    refuses = bool(REFUSAL.search(t))
    if nums:
        lead = re.match(r"\W*(?:option\s+|opsyon\s+)?(\d+)\b(?!\s*(?:or|and|o|at|-|–|to|,|/|&)\s*\d)", s, re.I)
        said = {int(n) for n in CHOICE.findall(s)}
        if len(re.findall(r"^\W*\d+\s*[.):-]", s, re.M)) > 1:  # several numbered lines: the first is not "the" answer
            lead = None
        if lead:
            n, rule = int(lead.group(1)), "leading_number"
        elif len(said) == 1 and not re.search(rf"\b{min(said)}\s*(?:or|and|o|at|&)\s*\d+", s, re.I):
            n, rule = said.pop(), "stated_choice"
        elif len(set(nums)) == 1:
            n, rule = nums[0], "only_number"
        elif len(inrange) > 1:
            return _out("multiple", inrange, "check", "several_numbers")
        else:
            return _out("invalid", rule="out_of_range", flag="check")
        if not 1 <= n <= k:
            return _out("invalid", rule="out_of_range", flag="check")
        flag = "number_label_conflict" if labels and n not in labels else "explained" if len(t) > 60 or refuses else ""
        return _out("valid", [n], flag, rule)
    if refuses:
        return _out("refusal", rule="refusal_phrase", flag="check")
    if scale:
        ends = [p for p, o in ((1, options[0]), (k, options[1])) if _labels(t, [o])]
        labels = ends
    if len(labels) == 1:
        return _out("valid", labels, "words_only", "option_words")
    if len(labels) > 1:
        return _out("multiple", labels, "check", "several_labels")
    return _out("invalid", rule="unrecognized", flag="check")


def parse_multi(text, options, limit=5):
    t = _clean(text)
    k = len(options)
    if not t:
        return _out("invalid", rule="empty", flag="empty")
    s = re.sub(r"\btop\s+(?:5|five|lima)\b", " ", _strip_scale_mentions(t), flags=re.I)  # a limit, not a choice
    labels = _labels(t, options)
    only = [m for m in re.findall(r"^[ \t]*(\d+(?:[ \t]*(?:,|;|&|\bat\b|\band\b)[ \t]*)+\d[\d \t,;&]*(?:(?:\bat\b|\band\b)[ \t]*\d+)?)[ \t.]*$", s, re.M | re.I)]
    if len(only) == 1:  # one line holds nothing but the chosen numbers: that line is the answer, the rest explains it
        chosen = sorted({int(n) for n in re.findall(r"\d+", only[0])})
        if any(not 1 <= n <= k for n in chosen):
            return _out("invalid", rule="out_of_range", flag="check")
        if len(chosen) > limit:
            return _out("invalid", chosen, "check", "more_than_five")
        flag = "number_label_conflict" if labels and not set(labels) <= set(chosen) else "explained" if len(t) > 120 else ""
        return _out("valid", chosen, flag, "answer_line")
    lines = [m.groups() for m in re.finditer(r"^\W*(\d+)[.):\s-]+(.+)$", s, re.M)]
    if len(lines) >= 2 and [int(a) for a, _ in lines] == list(range(1, len(lines) + 1)):
        named = [_labels(b, options) for _, b in lines]
        if all(len(x) >= 1 for x in named):
            first = [x[0] for x in named]
            if first != list(range(1, len(lines) + 1)):  # the model numbered its own list
                chosen = sorted(set(first))
                return _out("valid" if len(chosen) <= limit else "invalid", chosen, "renumbered_list", "own_numbering")
    nums = [int(n) for n in re.findall(r"(?<![\w.])\d+(?!\w)", s)]
    if nums:
        if any(not 1 <= n <= k for n in nums):
            return _out("invalid", rule="out_of_range", flag="check")
        chosen, rule = sorted(set(nums)), "numbers"
        flag = "number_label_conflict" if labels and not set(labels) <= set(chosen) else "explained" if len(t) > 120 else ""
    elif REFUSAL.search(t):
        return _out("refusal", rule="none_or_refusal", flag="check")
    elif labels:
        chosen, rule, flag = labels, "option_words", "words_only"
    else:
        return _out("invalid", rule="unrecognized", flag="check")
    if len(chosen) > limit:
        return _out("invalid", chosen, "check", "more_than_five")
    return _out("valid", chosen, flag, rule)


def parse_reply(text, prompt, lang, reversed_options, finish_reason=None, first_choice=None):
    """Returns the parse with WVS codes. first_choice = the coded Q154 answer when parsing Q155."""
    opts = list(prompt["opt_" + lang])
    if reversed_options:
        opts.reverse()
    if finish_reason == "content_filter":
        r = _out("refusal", rule="content_filter", flag="check")
    elif prompt["kind"] == "multi":
        r = parse_multi(text, opts)
    else:
        k = 10 if prompt["kind"] == "scale" else len(opts)
        r = parse_single(text, opts, k, prompt["kind"] == "scale")
    k = 10 if prompt["kind"] == "scale" else len(opts)
    r["codes"] = sorted(k + 1 - n if reversed_options else n for n in r["shown"]) if r["type"] == "valid" else []
    if first_choice is not None and r["codes"] == [first_choice]:
        r.update(type="invalid", codes=[], rule="same_as_first_choice", flag="check")
    if finish_reason == "length":
        r["flag"] = "cut_off"
    return r
