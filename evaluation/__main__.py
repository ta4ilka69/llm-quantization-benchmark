"""Grade a completed llama.cpp run (full dataset or subset) without changing its files."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean, median

from .data import VERSION, digest, read_run, records, references, sha256
from .grading import grade
from .sandbox import SETTINGS, sandbox
from .structured import structured_grade


def decisions(path):
    resolved = {}
    if path:
        for entry in records(path):
            key, score = entry["key"], entry["score"]
            if (key in resolved or type(score) not in (int, float) or not 0 <= score <= 1
                    or not isinstance(entry["note"], str) or not entry["note"].strip()):
                raise ValueError(f"Invalid or duplicate review: {key}")
            resolved[key] = {"score": score, "note": entry["note"]}
    return resolved


def evaluate(rows, tasks, runner, resolved):
    cache = {}
    scores, queue = [], []
    for row in rows:
        task = tasks[row["id"]]
        answer = row["answer"]
        # The same content gets the same ruling across formats and repeats.
        key = digest(json.dumps([task["id"], task["reference"], task.get("checks"),
                                 task.get("tests"), answer], ensure_ascii=False))
        structured = (row.get("prompt_version") == "v2" and task["type"] in {"math", "extraction"})
        if structured:
            key = digest("v2:" + key)
        if key not in cache:
            auto = structured_grade(task, answer) if structured else grade(task, answer, runner)
            review = resolved.pop(key, None)
            if auto["needs_review"] and not review:
                queue.append({"key": key, "id": task["id"], "answer": answer,
                              "reference": task["reference"], "checks": task.get("checks"),
                              "automatic": auto, "score": None, "note": ""})
            cache[key] = auto, review
        auto, review = cache[key]
        score = None if auto["needs_review"] else auto["score"]
        if review:
            score = review["score"]
        record = {k: row[k] for k in ("format", "repeat", "id", "type", "stop_type")}
        record.update(key=key, answer_sha256=digest(answer), automatic=auto, manual=review,
                      score=score, correct=None if score is None else score == 1)
        scores.append(record)
    if resolved:
        raise ValueError(f"Unknown review keys: {list(resolved)[:3]}")
    return scores, queue


def group_tasks(scores):
    by_task = defaultdict(list)
    for row in scores:
        by_task[row["format"], row["type"], row["id"]].append(row)
    categories = defaultdict(list)
    for (fmt, kind, _), repeats in by_task.items():
        categories[fmt, kind].append(repeats)
    return categories


def summarize(scores):
    summary = []
    for (fmt, kind), groups in group_tasks(scores).items():
        values = [g[0]["score"] for g in groups]
        counts = Counter(values)
        total = len(values)
        summary.append(dict(
            format=fmt, type=kind, tasks=total, correct=counts[1], wrong=counts[0],
            partial=sum(n for x, n in counts.items() if x is not None and 0 < x < 1),
            pending=counts[None], accuracy=None if counts[None] else counts[1]/total,
            mean_score=None if counts[None] else mean(values),
            changed_answers=sum(len({r["key"] for r in g}) > 1 for g in groups),
        ))
    return summary


def measurements(rows):
    """Report stops on all measured responses and medians over repeated trials."""
    result = []
    for (fmt, kind), tasks in group_tasks(rows).items():
        trials = [r for repeats in tasks for r in repeats]
        result.append(dict(
            format=fmt, type=kind, responses=len(trials),
            stops=dict(Counter(r["stop_type"] for r in trials)),
            max_input_tokens=max(r["input_tokens"] for r in trials),
            max_output_tokens=max(r["output_tokens"] for r in trials),
            max_peak_rss_bytes=max(r["peak_rss_bytes"] for r in trials),
            median_wall_ms=median(median(r["wall_ms"] for r in repeats) for repeats in tasks),
            median_predicted_ms=median(median(r["timings"]["predicted_ms"] for r in repeats)
                                       for repeats in tasks),
        ))
    return result


def save(path, rows):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--subset", type=Path, help="verify the ordered list of project task IDs")
    parser.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    tasks, datasets = references()
    subset = args.subset.read_text(encoding="utf-8-sig").splitlines() if args.subset else None
    rows = list(read_run(args.run, tasks, datasets, subset))
    resolved = decisions(args.decisions)
    config = json.loads((args.run / "config.json").read_text(encoding="utf-8"))
    meta = dict(**VERSION, sandbox=SETTINGS, run_datasets=config["datasets"],
                inputs={name: sha256(args.run / name) for name in
                        ["config.json", "tasks.jsonl", "results.jsonl"]},
                scripts={p.name: sha256(p) for p in Path(__file__).parent.glob("*.py")},
                prompt_version=rows[0]["prompt_version"], primary_repeat=1, task_count=config["task_count"],
                subset=config.get("subset", subset))
    if args.decisions:
        meta["decisions_sha256"] = sha256(args.decisions)
    with sandbox() as runner:
        scores, queue = evaluate(rows, tasks, runner, resolved)
    meta.update(summary=summarize(scores), measurements=measurements(rows), review_count=len(queue))
    args.output.mkdir(parents=True, exist_ok=False)
    save(args.output / "scores.jsonl", scores)
    save(args.output / "review.jsonl", queue)
    (args.output / "summary.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"{len(scores)} scores, {len(queue)} open reviews. See {args.output / 'summary.json'}")


if __name__ == "__main__":
    main()
