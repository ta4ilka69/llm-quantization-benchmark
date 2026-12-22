"""v2 fixtures contain no generated answers and run without a model."""
import json
from pathlib import Path
import tempfile
import unittest

from .__main__ import evaluate
from .data import ROOT, digest, format_prompts, load, read_run, records, references
from .structured import LABELS, NUMERIC_FIELDS, field_value, structured_grade
from .test_run import fixture


class StructuredTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks, cls.sources = references()

    def test_numeric_fields(self):
        for key, names in NUMERIC_FIELDS.items():
            task = self.tasks[key]
            labels = LABELS.get(key, {})
            fields = {name: task["checks"][labels.get(name, name)] for name in names}
            with self.subTest(key=key):
                verdict = structured_grade(task, json.dumps(fields))
                self.assertEqual((verdict["score"], verdict["needs_review"]), (1, False))
                fields[names[0]] = "-999999"
                verdict = structured_grade(task, json.dumps(fields))
                self.assertEqual(verdict["score"], (len(names) - 1) / len(names))
                self.assertFalse(verdict["needs_review"])

    def test_numbers_and_ambiguous_values(self):
        task = self.tasks["math-66"]
        answer = {"исходный бюджет": r"$\boxed{352\,000}$", "резерв": 34900,
                  "изменение в процентах": r"9{,}0625\%", "изменение": "−31 900"}
        verdict = structured_grade(task, json.dumps(answer))
        self.assertEqual(verdict["score"], 3/5)
        self.assertFalse(verdict["needs_review"])
        for text in ['{"резерв":34900,"резерв":1}', '{"резерв":true}', '{"резерв":34900',
                     '{"резерв":"34900 или 32"}', '{"изменение":"31900","рост":"1"}',
                     '{"изменение в процентах":"9.0625"}', '{"резерв":1,"лишнее":2}']:
            self.assertTrue(structured_grade(task, text)["needs_review"], text)
        task = self.tasks["math-74"]
        answer = {"P(<1500)": r"\frac{3}{20}", "P(300)": "1,2%", "P(2200)": "0.7821"}
        self.assertEqual(structured_grade(task, json.dumps(answer))["score"], 2/6)

    def test_final_list(self):
        task = self.tasks["math-53"]
        text = ("Ответ:\n- **Точка заказа:** 102 единицы\n- День заказа: 2\n"
                "- До поступления: 30\n- После поступления: 150")
        verdict = structured_grade(task, text)
        self.assertEqual(verdict["score"], 1)
        self.assertFalse(verdict["needs_review"])
        self.assertFalse(verdict["details"]["format_ok"])
        for bad in [text + "\n- День заказа: 3", text.replace("102", "1**02"),
                    text.replace("2\n", "2 единицы\n"), text.split("- После")[0]]:
            self.assertTrue(structured_grade(task, bad)["needs_review"])

    def test_previous_reviews(self):
        # This is a regression set, not an independent quality estimate for v2.
        pilot = ROOT / "results/mac/pilot/repeat"
        decisions = {r["key"]: r["score"] for r in records(pilot / "decisions.jsonl")}
        automatic = 0
        for row in records(pilot / "auto/review.jsonl"):
            verdict = structured_grade(self.tasks[row["id"]], row["answer"])
            if not verdict["needs_review"]:
                self.assertEqual(verdict["score"], decisions[row["key"]])
                automatic += 1
        self.assertGreater(automatic, 0)

    def test_derivation_requires_review(self):
        task = self.tasks["math-26"]
        verdict = structured_grade(task, 'Без расчёта.\nИТОГ\n{"x":1,"y":3,"z":2}')
        self.assertTrue(verdict["needs_review"])
        self.assertEqual(verdict["details"]["matched"], ["x", "y", "z"])

    def test_reference_fields(self):
        for key, task in self.tasks.items():
            if task["type"] != "extraction":
                continue
            with self.subTest(key=key):
                fields = {k: {"значение": v, "цитата": None} for k, v in task["fields"].items()}
                first = next(iter(fields.values()))
                first["цитата"] = [q[1:-1] for q in task["quotes"]]
                verdict = structured_grade(task, json.dumps(fields))
                self.assertEqual((verdict["score"], verdict["needs_review"]), (1, False))

    def test_extraction(self):
        task = self.tasks["extraction-26"]
        answer = {
            "Срок поставки": {"значение": "18.12.2026", "цитата": None},
            "ИНН": {"значение": None, "цитата": None},
            "Номер договора": {"значение": "ЛБ-047/26", "цитата": None},
        }
        verdict = structured_grade(task, json.dumps(answer))
        self.assertFalse(verdict["needs_review"])
        self.assertEqual(verdict["score"], 3/8)
        self.assertNotEqual(field_value("ЛБ-047/26"), field_value("ЛБ-47/26"))
        self.assertEqual(field_value("18 420"), "18420")
        self.assertEqual(field_value("3 декабря 2026 года, 12:00"), "03.12.2026 12:00")
        for quote, count in [(task["prompt"][:60], 1), ("Несуществующая цитата", 0)]:
            answer["Срок поставки"]["цитата"] = quote
            verdict = structured_grade(task, json.dumps(answer))
            self.assertTrue(verdict["needs_review"])
            self.assertEqual(verdict["details"]["quotes_found"], count)
        answer["Договор"] = answer["Номер договора"]
        self.assertTrue(structured_grade(task, json.dumps(answer))["needs_review"])

    def test_snapshot_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            ids = ["math-66", "extraction-26"]
            fixture(directory, ids)
            path = directory / "config.json"
            config = json.loads(path.read_text(encoding="utf-8"))
            snapshot = directory / "tasks.jsonl"
            rows = format_prompts(list(records(snapshot)), "v2")
            content = "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in rows)
            snapshot.write_bytes(content.encode())
            config["tasks_sha256"] = digest(content)

            def read():
                path.write_text(json.dumps(config), encoding="utf-8")
                return list(read_run(directory, self.tasks, self.sources))

            with self.assertRaisesRegex(ValueError, "Task prompts"):
                read()
            config["prompt_version"] = "v2"
            results = read()
            del config["prompt_version"]
            config["datasets"] = load([snapshot])[1]
            self.assertEqual(read(), results)
            row = dict(results[0], answer='{"резерв":34900}')
            scores, reviews = evaluate([row], self.tasks, None, {})
            self.assertFalse(reviews)
            self.assertEqual(scores[0]["score"], 1/5)
            legacy, _ = evaluate([dict(row, prompt_version="v1")], self.tasks, None, {})
            self.assertNotEqual(legacy[0]["key"], scores[0]["key"])
