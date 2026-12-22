"""Integration with the runner's file contract using synthetic answers only."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .__main__ import decisions, evaluate, measurements, save, summarize
from .data import ROOT, SETS, VERSION, digest, load, read_run, records, references, select


def fixture(directory, subset=None):
    smoke = ROOT / "experiments/llama_cpp/smoke"
    tasks, datasets = load(SETS)
    config = json.loads((smoke / "config.json").read_text(encoding="utf-8"))
    if subset is not None:
        config["subset"] = subset
        tasks = select(tasks, subset)
    snapshot = "".join(json.dumps(t, ensure_ascii=False, sort_keys=True) + "\n" for t in tasks)
    (directory / "tasks.jsonl").write_bytes(snapshot.encode())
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
    def test_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            ids = ["math-26", "mmlu-00017", "math-07"]
            fixture(directory, ids)
            tasks, sources = references()
            rows = list(read_run(directory, tasks, sources))
            self.assertEqual(len(rows), 27)
            stats = measurements(rows)
            self.assertEqual(len(stats), 6)
            self.assertEqual(sum(m["responses"] for m in stats), 27)
            self.assertEqual(stats[0]["stops"], {"eos": 6})
            self.assertGreater(stats[0]["median_predicted_ms"], 0)
            self.assertEqual(rows, list(read_run(directory, tasks, sources, ids)))
            scores, queue = evaluate(rows, tasks, None, {})
            self.assertEqual(len(queue), 1)
            for entry in summarize(scores):
                self.assertEqual(entry["tasks"], 2 if entry["type"] == "math" else 1)
            with self.assertRaisesRegex(ValueError, "Unexpected subset"):
                list(read_run(directory, tasks, sources, ids[::-1]))

            path = directory / "config.json"
            config = json.loads(path.read_text(encoding="utf-8"))
            for invalid in [[], ["unknown"], ids * 2, ids[:-1], ids[::-1], None]:
                path.write_text(json.dumps(dict(config, subset=invalid)), encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(read_run(directory, tasks, sources))
            del config["subset"]
            config["datasets"] = load([directory / "tasks.jsonl"])[1]
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Task prompts"):
                list(read_run(directory, tasks, sources))
            self.assertEqual(rows, list(read_run(directory, tasks, sources, ids)))

    def test_windows_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "Прогон Windows"
            directory.mkdir()
            fixture(directory)
            tasks, sources = references()
            path = directory / "config.json"
            config = json.loads(path.read_text(encoding="utf-8"))
            config["platform"] = "Windows-11"
            self.assertEqual(config["tasks_sha256"],
                             "3bbafb0c1cba5742262d15e64f194fa517e12ed069e9baed2229df41513304c4")

            def read(datasets):
                config["datasets"] = datasets
                path.write_bytes((json.dumps(config) + "\r\n").encode())
                return list(read_run(directory, tasks, sources))

            previous = VERSION["compatible_sources"]["bec2629"]
            old = [dict(s, sha256=previous.get(s["name"], s["sha256"])) for s in sources]
            current = read(sources)
            self.assertEqual(read(old), current)
            self.assertEqual(read(load([directory / "tasks.jsonl"])[1]), current)
            with self.assertRaisesRegex(ValueError, "Unknown source"):
                read(old[:3] + sources[3:])
            snapshot = directory / "tasks.jsonl"
            text = snapshot.read_text(encoding="utf-8").replace("Write a Python", "Change a Python", 1)
            snapshot.write_bytes(text.encode())
            config["tasks_sha256"] = digest(text)
            with self.assertRaisesRegex(ValueError, "Task prompts"):
                read(old)

    def test_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            fixture(directory)
            tasks, sources = references()
            rows = list(read_run(directory, tasks, sources))
            self.assertEqual(len(rows), 2700)
            with patch("evaluation.grading.run_tests", return_value=["pass"] * 3) as runner:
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
