"""Integration with the runner's file contract using synthetic answers only."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .__main__ import decisions, evaluate, save, summarize
from .data import ROOT, SETS, digest, load, read_run, records, references


def fixture(directory):
    smoke = ROOT / "experiments/llama_cpp/smoke"
    tasks, datasets = load(SETS)
    config = json.loads((smoke / "config.json").read_text(encoding="utf-8"))
    save(directory / "tasks.jsonl", tasks)
    snapshot = (directory / "tasks.jsonl").read_text(encoding="utf-8")
    config.update(datasets=datasets, task_count=len(tasks), tasks_sha256=digest(snapshot))
    (directory / "config.json").write_text(json.dumps(config), encoding="utf-8")
    references_by_id, _ = references()
    results = []
    for template in records(smoke / "results.jsonl"):
        if not template["warmup"]:
            continue
        results.append(template)
        for task in tasks:
            answer = references_by_id[task["id"]]["reference"]
            if task["id"] == "math-26":
                answer = "x = 1; y = 3" if template["repeat"] == 1 else ""
            results.append(dict(template, id=task["id"], type=task["type"],
                                answer=answer, warmup=False))
    save(directory / "results.jsonl", results)
    (directory / "complete").touch()


class RunTests(unittest.TestCase):
    def test_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            fixture(directory)
            tasks, sources = references()
            rows = list(read_run(directory, tasks, sources))
            self.assertEqual(len(rows), 2700)
            with patch("evaluation.grading.run_tests", return_value=([1, 2, 3], False)) as runner:
                scores, queue = evaluate(rows, tasks, None, {})
                self.assertEqual(runner.call_count, 75)
                self.assertEqual(len(queue), 1)
                summary = summarize(scores)
                self.assertEqual(len(summary), 12)
                for entry in summary:
                    if entry["type"] == "math":
                        self.assertEqual(entry["changed_answers"], 1)
                        self.assertIsNone(entry["accuracy"])
                        self.assertEqual(entry["pending"], 1)
                path = directory / "decisions.jsonl"
                save(path, [dict(queue[0], score=0.5, note="Нет z и проверки")])
                scores, queue = evaluate(rows, tasks, None, decisions(path))
                self.assertFalse(queue)
                for entry in summarize(scores):
                    if entry["type"] == "math":
                        self.assertEqual(entry["accuracy"], 74/75)
                        self.assertEqual(entry["mean_score"], 74.5/75)
                        self.assertEqual(entry["partial"], 1)
            with self.assertRaises(ValueError):
                list(read_run(directory, tasks, []))
            with self.assertRaises(ValueError):
                evaluate([], tasks, None, {"unknown": {}})
            with (directory / "results.jsonl").open("a") as out:
                print("{}", file=out)
            with self.assertRaises(ValueError):
                list(read_run(directory, tasks, sources))
