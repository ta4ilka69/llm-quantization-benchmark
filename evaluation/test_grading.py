import json
import os
import sys
import unittest

from .data import DATA, SETS, records, references
from .grading import equivalent, grade
from .sandbox import image_id


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks, _ = references()

    def test_sources(self):
        sys.path.insert(0, str(DATA / "_build"))
        from verify_task_sets import check_code_against_raw, check_qa_against_raw
        for path, verify in zip(SETS, (check_code_against_raw, check_qa_against_raw)):
            ok, problems = verify(list(records(path)))
            self.assertTrue(ok, problems)

    def test_controls(self):
        for key, task in self.tasks.items():
            if task["type"] == "code":
                continue
            with self.subTest(key=key):
                good = grade(task, task["reference"])
                self.assertEqual((good["score"], good["needs_review"]), (1, False))
                bad = "999999999"
                if task["type"] == "general_qa":
                    correct = json.loads(task["reference"])["answer"]
                    bad = json.dumps({"answer": "A" if correct != "A" else "B"})
                if task["type"] == "extraction":
                    bad = "\n".join(f"{name}: 999999999" for name in task["fields"])
                wrong = grade(task, bad)
                self.assertEqual(wrong["score"], 0)
                self.assertEqual(wrong["needs_review"], task["type"] == "extraction")
                self.assertEqual(grade(task, "")["score"], 0)

    def test_math_fields(self):
        for task in self.tasks.values():
            if task["type"] == "math":
                with self.subTest(key=task["id"]):
                    fields = task["checks"]
                    answer = "\n".join(f"{k}: {v}" for k, v in fields.items())
                    self.assertEqual(grade(task, answer)["score"], 1)
                    wrong = "\n".join(f"{k}: -99999" for k in fields)
                    self.assertEqual(grade(task, wrong)["score"], 0)

    def test_choice(self):
        task = self.tasks["mmlu-00017"]
        self.assertEqual(grade(task, "c")["score"], 1)
        self.assertFalse(grade(task, "c")["details"]["format_ok"])
        for text in ['{"answer":"C","answer":"B"}', "B or C", '{"answer": true}']:
            self.assertTrue(grade(task, text)["needs_review"])

    def test_tolerance(self):
        self.assertTrue(equivalent("−1 577,761", "-1577.76"))
        self.assertTrue(equivalent("2/6", "1/3"))
        self.assertFalse(equivalent("3.00001", "3"))
        self.assertFalse(equivalent("3", "3%"))
        task = self.tasks["math-01"]
        for value, full in [("0.00049425", True), ("0.000495", False)]:
            answer = task["reference"].replace("0,000494", value)
            self.assertEqual(grade(task, answer)["score"] == 1, full)
        self.assertEqual(grade(self.tasks["math-26"], "x = 1; y = 2; z = 3")["score"], 1/3)
        task = self.tasks["math-58"]
        self.assertEqual(grade(task, "\n".join(f"{k}: {v}" for k, v in task["checks"].items()))["score"], 1)

    def test_facts(self):
        task = self.tasks["extraction-54"]
        for value in ["ORD-817", "не ORD-00817"]:
            answer = task["reference"].replace("ORD-00817", value, 1)
            verdict = grade(task, answer)
            self.assertTrue(0 < verdict["score"] < 1 and verdict["needs_review"])
        partial = grade(task, task["reference"].split("Подтверждения:")[0])
        self.assertFalse(partial["needs_review"])
        self.assertEqual(partial["score"], 7/8)
        self.assertTrue(grade(task, task["reference"] + "\nЗаказ: ORD-1")["needs_review"])

    @unittest.skipUnless(os.getenv("MBPP_IMAGE"), "Set MBPP_IMAGE to run isolated controls")
    def test_docker(self):
        image = image_id(os.environ["MBPP_IMAGE"])
        for key, task in self.tasks.items():
            if task["type"] == "code":
                with self.subTest(key=key):
                    self.assertEqual(grade(task, task["reference"], image)["score"], 1)
                    self.assertEqual(grade(task, "raise AssertionError()", image)["score"], 0)
        task = self.tasks["mbpp-011"]
        partial = grade(task, "def remove_Occ(s,c): return 'heo'", image)
        self.assertEqual(partial["score"], 1/3)
        self.assertEqual(grade(task, "raise SystemExit(0)", image)["score"], 0)
        self.assertTrue(grade(task, "while True: pass", image)["details"]["timeout"])
