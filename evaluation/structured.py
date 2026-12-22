"""Conservative checks for v2. Unresolved fields never silently become final grades."""
import json
import re

from experiments.llama_cpp.prompts import NUMERIC_FIELDS

from .grading import SCALAR, equivalent, fact, grade, normal, result, unique

# Convert only the public wording that differs from the internal rubric.
LABELS = {
    "math-66": {"изменение": "рост", "изменение в процентах": "рост в процентах"},
    "math-75": {"разница стоимости": "экономия", "разница времени": "задержка"},
}
ALIASES = {
    "номер договора": "договор", "действующий поставщик": "поставщик",
    "окончательное количество": "количество", "срок поставки": "срок",
    "номер телефона": "телефон", "адрес электронной почты": "электронная почта",
    "e-mail": "электронная почта", "инн организации": "инн",
    "время отката": "откат", "причина отката": "причина",
    "затронутая платформа": "платформа", "основной докладчик": "докладчик",
    "формат участия": "формат", "ведущий": "ведёт обсуждение",
}
MONTHS = ("января февраля марта апреля мая июня июля августа сентября октября ноября декабря").split()
MISSING = {"не указан", "не указана", "не указано", "не приведен", "не приведена", "нет данных"}


def parse_object(text):
    # Keep decimals as written. Floats would lose precision before comparison.
    obj = json.loads(text, object_pairs_hook=unique, parse_float=str, parse_int=str)
    if not isinstance(obj, dict) or not obj:
        raise ValueError("Expected a non-empty object")
    return obj


def number(value):
    text = normal(value)
    for left, right in [("$$", "$$"), ("$", "$"), (r"\(", r"\)"), (r"\[", r"\]")]:
        if text.startswith(left) and text.endswith(right):
            text = text[len(left):-len(right)].strip()
            break
    if text.startswith(r"\boxed{") and text.endswith("}"):
        text = text[7:-1].strip()
    text = text.replace(r"\%", "%").replace(r"\,", " ").replace("{,}", ",")
    text = re.sub(r"\s+%$", "%", text)
    text = re.sub(r"^([+-]?)\\d?frac\{(\d+)\}\{([1-9]\d*)\}(%)?$", r"\1\2/\3\4", text)
    return re.sub(r"(?<=\d) (?=\d{3}\b)", "", text)


# Only an explicitly marked, complete final list can replace a numeric JSON object.
FINAL_NAMES = {
    "исходный бюджет с резервом": "исходный бюджет",
    "исходный бюджет (с резервом)": "исходный бюджет",
    "абсолютное изменение": "изменение", "процентное изменение": "изменение в процентах",
    "новый резерв": "резерв", "вечер оформления": "день заказа",
    "остаток перед поступлением": "до поступления", "запас после поступления": "после поступления",
}


def final_list(task, text):
    names = NUMERIC_FIELDS.get(task["id"])
    if not names or ('"' in text and "{" in text):
        return None
    text = re.sub(r"(?<!\w)\*\*([^*\n]+)\*\*(?!\w)", r"\1", text)
    parts = re.split(r"(?im)^[# \t✅]*(?:ответ|итог)[ \t]*:[ \t]*$", text)
    if len(parts) != 2:
        return None
    fields = {}
    for line in parts[1].strip().splitlines():
        match = re.fullmatch(r"[-•] +([^:=]+?) *[:=] *(.+)", line.strip())
        if not match:
            return None
        name = fact(match[1])
        name = FINAL_NAMES.get(name, name)
        if name in fields:
            return None
        value = match[2]
        if task["id"] in {"math-58", "math-66"} and name != "изменение в процентах":
            value = re.sub(r" (?:руб\.?|рублей|₽)$", "", value)
        if task["id"] == "math-53" and name != "день заказа":
            value = re.sub(r" единиц(?:а|ы)?$", "", value)
        fields[name] = value
    return fields if fields.keys() == set(names) else None


def math_json(task, text):
    key = task["id"]
    prefix, marker, payload = text.rpartition("ИТОГ")
    fallback = final_list(task, text) if not marker and not text.startswith("{") else None
    fields = fallback or parse_object(payload)
    checks = task["checks"]
    matched, different, unresolved = [], {}, []
    seen = set()
    for name, value in fields.items():
        name = LABELS.get(key, {}).get(name, name)
        if name in seen:
            raise ValueError("Duplicate label")
        seen.add(name)
        if name not in checks or not isinstance(value, str):
            unresolved.append(name)
            continue
        actual = number(value)
        target = checks[name]
        ratio = (key == "math-70" and name == "брак") or (key == "math-74" and name.startswith("P("))
        if equivalent(actual, target, exact=key in {"math-66", "math-74"}, ratio=ratio):
            matched.append(name)
        elif (SCALAR.fullmatch(actual) and SCALAR.fullmatch(target)
              and (ratio or actual.endswith("%") == target.endswith("%"))):
            different[name] = value
        else:
            unresolved.append(name)
    numeric = key in NUMERIC_FIELDS
    review = not numeric or bool(prefix.strip() or unresolved)
    return result(len(matched) / len(checks), review, matched=matched, different=different,
                  unresolved=unresolved, missing=sorted(checks.keys() - seen),
                  check_derivation=not numeric or bool(prefix.strip()),
                  format_ok=(not marker and not fallback if numeric else bool(marker and prefix.strip())))


def field_value(value):
    text = fact(value)
    if text in MISSING:
        return None
    if re.fullmatch(r"[0-9]{1,3}(?: [0-9]{3})+", text):
        return text.replace(" ", "")
    # Full dates only. Leave version numbers, time zones and identifiers intact.
    date = re.fullmatch(r"(\d{1,2}) (" + "|".join(MONTHS) + r") (\d{4})(?: года| г\.?)?(.*)", text)
    if date:
        day, month, year, rest = date.groups()
        text = f"{int(day):02}.{MONTHS.index(month)+1:02}.{year}{rest}"
    return re.sub(r"^(\d\d\.\d\d\.\d{4})(?:, | в | )(\d\d:\d\d)", r"\1 \2", text)


def extraction_json(task, text):
    fields = task["fields"]
    labels = {fact(k): k for k in fields}
    source = normal(task["prompt"])
    references = {normal(q[1:-1]) for q in task["quotes"]}
    seen, matched, unresolved, different = set(), [], [], []
    found, invalid = [], []
    for label, item in parse_object(text).items():
        label = fact(label)
        key = labels.get(label) or labels.get(fact(ALIASES.get(label, label)))
        if not key:
            unresolved.append(label)
            continue
        if key in seen or not isinstance(item, dict) or set(item) != {"значение", "цитата"}:
            raise ValueError("Duplicate or malformed field")
        seen.add(key)
        value, quote = item["значение"], item["цитата"]
        quotes = quote if isinstance(quote, list) else ([] if quote is None else [quote])
        if (value is not None and not isinstance(value, str)) or not all(isinstance(q, str) for q in quotes):
            raise ValueError("Invalid value or quote")
        expected = field_value(fields[key])
        actual = field_value(value) if value is not None else None
        if actual == expected:
            matched.append(key)
        else:
            different.append(key)
        if actual is None and quotes:
            unresolved.append(key)
        for quote in quotes:
            quote = normal(quote)
            if quote.startswith("«") and quote.endswith("»") and quote[1:-1] in references:
                quote = quote[1:-1]
            if quote and quote in source:
                found.append(quote)
            else:
                invalid.append(key)
    # A true quotation may still refer to the wrong decision. Auto-credit only
    # the complete reference evidence, allowing repeated citations across fields.
    supported = set(found) == references and not invalid
    review = bool(unresolved or different or invalid or (found and not supported))
    return result((len(matched) + int(supported)) / (len(fields) + 1), review,
                  matched=matched, missing=sorted(fields.keys() - seen), unresolved=unresolved,
                  different=different,
                  quotes_found=len(found), invalid_quotes=invalid, reference_quotes=supported,
                  format_ok=not unresolved)


def structured_grade(task, answer):
    text = answer.strip()
    if not text:
        return result(0, reason="empty", format_ok=False)
    fence = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n```", text, re.S | re.I)
    if fence:
        text = fence[1].strip()
    try:
        verdict = math_json(task, text) if task["type"] == "math" else extraction_json(task, text)
    except (ValueError, RecursionError):
        # Keep legacy matches as reviewer hints even for truncated JSON.
        verdict = grade(task, answer)
        verdict["needs_review"] = True
        verdict["details"].update(format_ok=False, reason="check_unstructured_answer")
    if fence:
        verdict["details"]["format_ok"] = False
    return verdict
