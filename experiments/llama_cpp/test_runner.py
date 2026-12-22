import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from prompts import format_prompts
from run import CONTEXT, GENERATION, ORDER, run_task
from tasks import SETS, chat, load, read_tasks


class TaskTests(unittest.TestCase):
    def test_project_sets(self):
        rows, sources = load(SETS)
        self.assertEqual([75] * 4, [s["count"] for s in sources])
        self.assertEqual(300, len(rows))
        for row in rows:
            self.assertEqual(set(row), {"id", "type", "prompt"})
            self.assertNotIn("**Ответ**", row["prompt"])

    def test_versions(self):
        rows, _ = load(SETS)
        self.assertEqual(GENERATION["n_predict"], 7168)
        self.assertEqual(format_prompts(rows, "v1"), rows)
        with self.assertRaises(ValueError):
            format_prompts(rows, "unknown")
        for old, new in zip(rows, format_prompts(rows, "v2"), strict=True):
            self.assertEqual(old != new, old["type"] in {"extraction", "math"})
            self.assertTrue(new["prompt"].startswith(old["prompt"]))
            self.assertEqual(set(new), {"id", "type", "prompt"})

    def test_input_boundaries(self):
        text = "## Задача 01. Title\n**Задание**\nA\nB\n**Ответ**\nsecret"
        path = Path("matematika.md")
        self.assertEqual(next(read_tasks(path, text))["prompt"], "A\nB")
        with self.assertRaises(ValueError):
            list(read_tasks(path, text.replace("**Ответ**", "")))
        row = dict(id="x", type="qa", prompt="question", expected="secret")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.jsonl"
            path.write_text(json.dumps(row), encoding="utf-8")
            self.assertEqual(load([path])[0][0]["prompt"], "question")
            with self.assertRaises(ValueError):
                load([path, path])

    def test_design(self):
        self.assertEqual(len(ORDER), 3)
        for column in zip(*ORDER):
            self.assertEqual(set(column), {"BF16", "Q8_0", "Q4_0"})
        self.assertTrue(chat("hi").endswith("assistant\n<think>\n\n</think>\n\n"))
        self.assertFalse(GENERATION["cache_prompt"])
        self.assertEqual(0, GENERATION["temperature"])

    def test_refuse_overflow_or_changed_tokenizer(self):
        client = Mock()
        row = load([])[0][0]
        client.request.return_value = {"tokens": [1] * (CONTEXT - GENERATION["n_predict"] + 1)}
        with self.assertRaisesRegex(ValueError, "context"):
            run_task(client, row, {})
        client.request.return_value = {"tokens": [1]}
        with self.assertRaisesRegex(ValueError, "tokenizer"):
            run_task(client, row, {row["id"]: "other"})
        client.measure.assert_not_called()

    def test_refuse_partial_prefill(self):
        client = Mock()
        client.request.return_value = {"tokens": [1, 2]}
        client.measure.return_value = ({"truncated": False, "tokens_evaluated": 2,
                                        "timings": {"prompt_n": 1}}, {})
        with self.assertRaisesRegex(ValueError, "cached"):
            run_task(client, load([])[0][0], {})
