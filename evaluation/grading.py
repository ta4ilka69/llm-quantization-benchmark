"""Conservative content grading. A suggestion pending review is never final."""
from fractions import Fraction
import json
import re

from .sandbox import run_tests


def result(score, review=False, **details):
    return {"score": score, "needs_review": review, "details": details}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def qa(task, answer):
    expected = json.loads(task["reference"])["answer"]
    try:
        obj = json.loads(answer, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        obj = None
    if isinstance(obj, dict) and list(obj) == ["answer"] and isinstance(obj["answer"], str):
        letter = obj["answer"]
        if letter in list("ABCD"):
            return result(int(letter == expected), choice=letter, format_ok=True)
        answer = letter.strip()
    match = re.fullmatch(r"(?i)(?:answer\s*:\s*)?([a-d])[.)]?", answer)
    if match:
        choice = match[1].upper()
        return result(int(choice == expected), choice=choice, format_ok=False)
    return result(0, True, format_ok=False, reason="ambiguous_choice")


def normal(text):
    return " ".join(text.strip().split()).replace("−", "-")


def fact(text):
    return normal(text).casefold().replace("ё", "е").removesuffix(".")


def extraction(task, answer):
    body, _, evidence = answer.partition("Подтверждения:")
    pairs = {}
    ambiguous = False
    for line in body.splitlines():
        if not line.strip():
            continue
        key, sep, value = line.strip().removeprefix("- ").partition(":")
        label = fact(key.strip("*"))
        if not sep or label in pairs:
            ambiguous = True
        pairs[label] = fact(value.lstrip("*"))
    fields = task["fields"]
    matched = []
    different = []
    for key, value in fields.items():
        actual = pairs.pop(fact(key), None)
        if actual is not None and value.rstrip(".").isdigit():
            actual = re.sub(r"(?<=\d) (?=\d{3}\b)", "", actual)
        if actual == fact(value):
            matched.append(key)
        elif actual is not None:
            different.append(key)
    citations = [normal(q) for q in task["quotes"]]
    supplied = [normal(q) for q in evidence.splitlines() if q.strip()]
    source = normal(task["prompt"])
    verified = [q for q in supplied if q.startswith("«") and q.endswith("»")
                and len(q) > 2 and q[1:-1] in source]
    supported = sorted(supplied) == sorted(citations)
    # An alternative quotation may support the same fact. Source membership
    # alone cannot establish that link.
    review = ambiguous or bool(pairs or different) or (bool(supplied) and not supported)
    # A missing line in a labelled list is a clear omission. A paraphrase
    # or unlabelled answer needs a reader, even if some values occur verbatim.
    mentions = [k for k, v in fields.items() if k not in matched and
                re.search(r"(?<!\w)" + re.escape(fact(v)) + r"(?!\w)", fact(body))]
    return result((len(matched) + int(supported)) / (len(fields) + 1), review,
                  matched=matched, missing_or_different=sorted(set(fields) - set(matched)),
                  value_mentions=mentions, quotes_found=len(verified), reference_quotes=supported)


SCALAR = re.compile(r"[+-]?(?:[0-9]+(?:[.,][0-9]+)?|[0-9]+/[1-9][0-9]*)%?")
DECIMAL = re.compile(r"(?<![\w.,])[+-]?[0-9]+[.,][0-9]+%?")


def equivalent(value, expected, *, exact=False, ratio=False):
    value, expected = normal(value), normal(expected)
    if not SCALAR.fullmatch(expected):
        return value == expected
    value = re.sub(r"(?<=\d) (?=\d{3}\b)", "", value)
    if not SCALAR.fullmatch(value) or len(value) > 100:
        return False
    if not ratio and value.endswith("%") != expected.endswith("%"):
        return False
    actual = Fraction(value.rstrip("%").replace(",", "."))
    target = Fraction(expected.rstrip("%").replace(",", "."))
    if ratio:
        actual /= 100 if value.endswith("%") else 1
        target /= 100 if expected.endswith("%") else 1
    digits = len(expected.rstrip("%").partition(".")[2])
    if exact or digits <= 1:
        return actual == target
    return abs(actual - target) < Fraction(1, 2 * 10**digits)


def math_answer(task, answer):
    expected = task["checks"]
    exact = task["id"] in {"math-66", "math-74"}

    def matches(key, value):
        ratio = ((task["id"] == "math-70" and key == "брак") or
                 (task["id"] == "math-74" and key.startswith("P(")))
        return equivalent(value, expected[key], exact=exact, ratio=ratio)

    ref = normal(task["reference"])
    text = normal(answer)
    # In a matching derivation allow more precision only for declared results.
    ref_numbers = DECIMAL.findall(ref)
    numbers = DECIMAL.findall(text)
    rounded = set(expected.values())
    if DECIMAL.split(ref) == DECIMAL.split(text):
        differences = []
        for actual, target in zip(numbers, ref_numbers, strict=True):
            if actual == target:
                continue
            target = target.replace(",", ".")
            if target not in rounded or not equivalent(actual, target, exact=exact):
                differences.append({"expected": target, "actual": actual})
        if not differences:
            return result(1, reason="matching_derivation")
        return result(max(0, 1 - len(differences) / len(expected)), True,
                      differences=differences, reason="check_changed_numbers")

    # Extract explicitly labelled results, not a bag of numbers from the prompt.
    matched, different = [], {}
    remaining = answer.strip()
    for key, target in expected.items():
        label = re.escape(key)
        prefix = rf"(?:^|(?<=[\n;])|(?<=, ))[ \t-]*{label}[ \t]*[:=≈][ \t]*"
        if SCALAR.fullmatch(target):
            value = r"([+−-]?[0-9]+(?:[ \u00a0\u202f][0-9]{3})*(?:[.,/][0-9]+)?%?)"
        else:
            value = "(" + re.escape(target) + ")"
        pattern = prefix + value + r"(?=\.?[ \t]*(?:$|[;\n]|, ))"
        values = re.findall(pattern, remaining, re.I)
        if len(values) == 1:
            if matches(key, values[0]):
                matched.append(key)
            else:
                different[key] = values[0]
            remaining = re.sub(pattern, "", remaining, flags=re.I)
    numeric_only = task["id"] in {"math-53", "math-58", "math-66", "math-68",
                                   "math-70", "math-74", "math-75"}
    if numeric_only and not remaining.strip(" ;,.\n\t") and (matched or different):
        return result(len(matched) / len(expected), matched=matched, different=different)
    if SCALAR.fullmatch(text) and not any(matches(key, text) for key in expected):
        return result(0, reason="wrong_number")
    return result(len(matched) / len(expected), True, matched=matched, different=different,
                  reason="verify_calculations_and_explanation")


def grade(task, answer, runner=None):
    text = answer.strip()
    if not text:
        return result(0, reason="empty")
    kind = task["type"]
    fence = re.fullmatch(r"```(?:python|py|json)?\s*\n(.*?)\n```", text, re.S | re.I)
    if fence:
        text = fence[1].strip()
    if kind == "general_qa":
        verdict = qa(task, text)
        if fence:
            verdict["details"]["format_ok"] = False
        return verdict
    if kind == "code":
        outcomes = run_tests(runner, task, text)
        passed = [i for i, status in enumerate(outcomes, 1) if status == "pass"]
        review = (any(s not in ("pass", "fail") for s in outcomes)
                  or "```" in text or "assertion passed" in text or "_exit" in text)
        return result(len(passed) / len(outcomes), review, passed=passed, outcomes=outcomes,
                      total=len(outcomes), timeout="limit" in outcomes, format_ok="```" not in answer)
    if kind == "math":
        return math_answer(task, text)
    if kind == "extraction":
        return extraction(task, text)
    raise ValueError(kind)
