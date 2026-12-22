"""Read benchmark prompts without answers, or build independent smoke data."""
import hashlib
import json
from pathlib import Path
import re

from prepare import ROOT

DATA = ROOT.parents[1] / "task_sets"
MARKDOWN = {"matematika.md": "math", "izvlechenie-informacii.md": "extraction"}
SETS = [DATA / name for name in ("kod.jsonl", "obschie-voprosy.jsonl", *MARKDOWN)]


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def chat(prompt):
    # Qwen3 tokenizer_config.json, one user turn, enable_thinking=False.
    return f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


def read_tasks(path, text):
    if path.suffix == ".jsonl":
        for line in text.splitlines():
            if line.strip():
                row = json.loads(line)
                yield {k: row[k] for k in ("id", "type", "prompt")}
    elif path.name in MARKDOWN:
        kind = MARKDOWN[path.name]
        sections = re.split(r"(?m)^## Задача (\d+)\. [^\n]+$", text)
        for number, body in zip(sections[1::2], sections[2::2], strict=True):
            if body.count("**Задание**") != 1 or body.count("**Ответ**") != 1:
                raise ValueError(f"{path.name}, {number}: missing or ambiguous markers")
            _, prompt = body.split("**Задание**")
            prompt, _ = prompt.split("**Ответ**")
            yield {"id": f"{kind}-{number}", "type": kind, "prompt": prompt.strip()}
    else:
        raise ValueError(f"Unknown input format: {path.name}")


def smoke():
    yield {"id": "dev-qa", "type": "qa", "prompt":
           "В среду занятие проходило в музее, в пятницу в парке. Где было занятие в среду? Ответь одним словом."}
    yield {"id": "dev-math", "type": "math", "prompt":
           "В коробке 4 ряда по 7 карандашей. Убрали 3 карандаша. Сколько осталось? Ответь числом."}
    yield {"id": "dev-code", "type": "code", "prompt":
           "Write a Python function triple(x) returning x multiplied by three. Return only code."}
    lines = [f"Запись {i:04d}. Группа {i % 17} получила {i % 53 + 1} тетрадей." for i in range(900)]
    yield {"id": "dev-long", "type": "extraction", "prompt":
           "Учебный журнал выдачи тетрадей.\n" + "\n".join(lines) +
           "\nСколько тетрадей выдали в записи 0456? Ответь только числом."}


def load(paths):
    rows, sources = [], []
    if not paths:
        rows.extend(smoke())
    for path in paths:
        raw = path.read_bytes()
        items = list(read_tasks(path, raw.decode("utf-8-sig").replace("\r\n", "\n")))
        if not items:
            raise ValueError(f"Empty dataset: {path}")
        sources.append({"name": path.name, "sha256": hashlib.sha256(raw).hexdigest(), "count": len(items)})
        rows.extend(items)
    seen = set()
    for row in rows:
        if not all(isinstance(s, str) and s.strip() for s in row.values()) or row["id"] in seen:
            raise ValueError(f"Empty field or duplicate id: {row['id']}")
        seen.add(row["id"])
    return rows, sources


def select(rows, ids):
    """Select project prompts in the exact order declared before inference."""
    by_id = {row["id"]: row for row in rows}
    if not ids or len(ids) != len(set(ids)) or not by_id.keys() >= set(ids):
        raise ValueError("Expected a non-empty list of unique project task IDs")
    return [by_id[key] for key in ids]
