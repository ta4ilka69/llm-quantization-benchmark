"""Use the runner's IDs, prompts, snapshot checks and source hashes."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/llama_cpp"))
from check_run import check
from prepare import sha256
from prompts import format_prompts
from tasks import DATA, SETS, digest, load, select

RUBRIC = DATA / "math_checks.json"
VERSION = json.loads((DATA / "evaluation.json").read_text(encoding="utf-8"))


def records(path):
    with path.open(encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                yield json.loads(line)


def references():
    rows, sources = load(SETS)
    if sources != VERSION["datasets"] or sha256(RUBRIC) != VERSION["rubric_sha256"]:
        raise ValueError("Reference data differ from task_sets/evaluation.json")
    if len(rows) != 300 or any(s["count"] != 75 for s in sources):
        raise ValueError("Expected 4 × 75 tasks")
    by_id = {row["id"]: row for row in rows}
    for path in SETS[:2]:
        for item in records(path):
            row = by_id[item["id"]]
            if item["type"] == "code":
                row.update(reference=item["reference_solution"], tests=item["tests"],
                           test_imports=item["test_imports"])
            else:
                row["reference"] = json.dumps(item["expected"])
    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))
    if set(rubric) != {r["id"] for r in rows if r["type"] == "math"}:
        raise ValueError("Incomplete math rubric")
    for path in SETS[2:]:
        prompts, _ = load([path])
        parts = path.read_text(encoding="utf-8-sig").split("**Ответ**")[1:]
        for prompt, part in zip(prompts, parts, strict=True):
            row = by_id[prompt["id"]]
            answer = re.split(r"(?m)^# ", part.split("\n## ")[0])[0].strip()
            if not answer:
                raise ValueError(row["id"])
            row["reference"] = answer
            if row["type"] == "math":
                row["checks"] = rubric[row["id"]]
            else:
                facts, quotes = answer.split("Подтверждения:")
                fields = [line[2:].split(": ", 1) for line in facts.strip().splitlines()]
                row["fields"] = dict(fields)
                row["quotes"] = quotes.strip().split("\n\n")
                if (len(fields) != len(row["fields"]) or not fields or
                        any(not q.startswith("«") or not q.endswith("»") or
                            q[1:-1] not in row["prompt"] for q in row["quotes"])):
                    raise ValueError(f"{row['id']}: check fields and quotations")
    return by_id, sources


def read_run(directory, tasks, sources, subset=None):
    groups = check(directory)
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    # The runner can replay its own snapshot. Older --all-sets runs used
    # the same prompts but different reference sections in both Markdown files.
    expected, _ = load(SETS)
    if "subset" in config:
        if not isinstance(config["subset"], list) or not all(isinstance(k, str) for k in config["subset"]):
            raise ValueError("Invalid subset")
        if subset is not None and subset != config["subset"]:
            raise ValueError("Unexpected subset")
        subset = config["subset"]
    if subset is not None:
        expected = select(expected, subset)
    replay = [{"name": "tasks.jsonl", "count": len(expected), "sha256": config["tasks_sha256"]}]
    snapshot = list(records(directory / "tasks.jsonl"))
    versions = [config.get("prompt_version", "v1")]
    if config["datasets"] == replay and "prompt_version" not in config:
        # --tasks replays the saved text verbatim, without a second suffix.
        versions.append("v2")
    version = next((v for v in versions if snapshot == format_prompts(expected, v)), None)
    if version is None:
        raise ValueError("Task prompts, IDs, types or order differ")
    allowed = [sources, replay]
    for hashes in VERSION["compatible_sources"].values():
        allowed.append([dict(s, sha256=hashes.get(s["name"], s["sha256"])) for s in sources])
    if config["datasets"] not in allowed:
        raise ValueError("Unknown source dataset version")
    formats = config["order"][0]
    if (not formats or len(set(formats)) != len(formats)
            or any(sorted(order) != sorted(formats) for order in config["order"])):
        raise ValueError("Inconsistent formats")
    for (_, key), rows in groups.items():
        for row in rows:
            if row["type"] != tasks[key]["type"] or not isinstance(row["answer"], str):
                raise ValueError(f"{key}: invalid result")
            yield dict(row, prompt_version=version)
