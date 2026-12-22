import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest

from .data import DATA, SETS, records, references
from .grading import equivalent, grade
from .sandbox import sandbox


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

    def test_exact_probabilities(self):
        for case, key, value, correct in [
            ("math-70", "брак", "0,03", True),
            ("math-70", "брак", "3/100", True),
            ("math-74", "P(<1500)", "15%", True),
            ("math-74", "P(<1500)", "0,1549", False),
            ("math-66", "рост в процентах", "9,06251%", False),
        ]:
            with self.subTest(case=case, value=value):
                task = self.tasks[case]
                fields = {**task["checks"], key: value}
                answer = "\n".join(f"{k}: {v}" for k, v in fields.items())
                verdict = grade(task, answer)
                self.assertEqual(verdict["score"] == 1, correct)
                self.assertFalse(verdict["needs_review"])
        task = self.tasks["math-74"]
        self.assertTrue(grade(task, task["reference"].replace("0,15.", "0,1549."))["needs_review"])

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

    def test_wasi(self):
        with sandbox() as runner:
            for key, task in self.tasks.items():
                if task["type"] == "code":
                    with self.subTest(key=key):
                        good = grade(task, task["reference"], runner)
                        self.assertEqual(good["score"], 1, good)
                        bad = grade(task, "raise AssertionError()", runner)
                        self.assertEqual(bad["details"]["outcomes"], ["fail"] * len(task["tests"]))
            task = self.tasks["mbpp-011"]
            partial = grade(task, "def remove_Occ(s,c): return 'heo'", runner)
            self.assertEqual(partial["score"], 1/3)
            self.assertEqual(grade(task, "raise SystemExit(0)", runner)["score"], 0)
            self.assertEqual(runner.check("import os; os._exit(73)", "assert False"), "fail")
            self.assertEqual(runner.check("while True: pass", "assert True"), "limit")
            self.assertEqual(runner.check("import time; time.sleep(20)", "assert True"), "limit")
            self.assertEqual(runner.check("x = 1", "assert x == 1"), "pass")

    def test_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", {"MBPP_HOST": "private"}):
            marker = Path(tmp) / "host.txt"
            marker.write_text("host", encoding="utf-8")
            with sandbox() as runner:
                self.assertEqual(runner.check("import os", "assert 'MBPP_HOST' not in os.environ"), "pass")
                self.assertEqual(runner.check(f"open({str(marker)!r}).read()", "assert True"), "fail")
                self.assertEqual(runner.check("open('/lib/new.txt', 'w')", "assert True"), "fail")
                self.assertIn(runner.check("import socket; socket.socket()", "assert True"),
                              ("fail", "environment"))
                self.assertEqual(runner.check("a = bytearray(150 * 1024**2)", "assert True"),
                                 "environment")
                self.assertEqual(runner.check("import math; math.pi = 0", "assert math.pi == 0"), "pass")
                self.assertEqual(runner.check("import math", "assert math.pi > 3"), "pass")
            self.assertEqual(marker.read_text(encoding="utf-8"), "host")
            with patch("evaluation.sandbox.ARCHIVE", marker):
                with self.assertRaisesRegex(ValueError, "Checksum"):
                    with sandbox():
                        self.fail("A modified archive must never run")
