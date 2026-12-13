"""Independent check of the assembled task sets.

    python -I verify_task_sets.py

Checks record counts, agreement with the saved raw rows, reference solutions,
the wrong-stub behaviour, the report, the independent solutions of the code set,
and a rebuild from the saved raw rows.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from code_checker import read_records, run_solution, stub_for
from build_task_sets import LETTERS, MAX_INPUT_TOKENS, RAW_DIRS, mbpp_static_reason
from independent_solutions import SAMPLES, review_record

BUILD_DIR = Path(__file__).resolve().parent
OUTPUT_FILES = ["kod.jsonl", "obschie-voprosy.jsonl", "kod.md", "obschie-voprosy.md"]
TASKS_PER_SET = 75
SUBJECTS_USED = 56
SUBJECTS_WITH_TWO = 19


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_raw(name, key):
    raw = json.loads((RAW_DIRS[name] / "raw.json").read_text(encoding="utf-8"))
    # MBPP keeps task_id inside the row; MMLU keeps row_idx on the page item.
    table = {}
    for item in raw["rows"]:
        owner = item if key in item else item["row"]
        table[owner[key]] = item["row"]
    return raw, table


def check_records(records_by_file):
    problems = []
    for name, records in records_by_file.items():
        if len(records) != TASKS_PER_SET:
            problems.append(f"{name}: записей {len(records)}, ожидалось {TASKS_PER_SET}")
        if [record["number"] for record in records] != list(range(1, TASKS_PER_SET + 1)):
            problems.append(f"{name}: номера задач не идут по порядку от 1 до {TASKS_PER_SET}")
        ids = [record["id"] for record in records]
        if len(set(ids)) != len(ids):
            problems.append(f"{name}: есть повторяющиеся идентификаторы")
        for record in records:
            if record["prompt"] != record["instruction"] + "\n\n" + record["task_text"]:
                problems.append(f"{name}: {record['id']}: prompt не совпадает с instruction + task_text")
    return not problems, problems


def check_markdown(path, records, text_field):
    text = path.read_text(encoding="utf-8")
    headers = [line for line in text.splitlines() if line.startswith("## ")]
    expected = [f"## Задача {record['number']:02d}. {record['title']}" for record in records]
    problems = []
    if len(headers) != TASKS_PER_SET or headers != expected:
        problems.append(f"{path.name}: заголовков задач {len(headers)}, ожидалось {TASKS_PER_SET}, "
                        "порядок или заголовки отличаются от JSONL")
    if text.count("**Задание**") != TASKS_PER_SET or text.count("**Ответ**") != TASKS_PER_SET:
        problems.append(f"{path.name}: число блоков «Задание»/«Ответ» не равно {TASKS_PER_SET}")
    missing = [record["id"] for record in records if record[text_field] not in text]
    if missing:
        problems.append(f"{path.name}: нет текста задач {missing[:5]}")
    return not problems, problems


def check_code_against_raw(records):
    raw, rows = load_raw("mbpp", "task_id")
    problems = []
    for record in records:
        row = rows[record["source"]["task_id"]]
        if record["source"]["revision"] != raw["revision"]:
            problems.append(f"{record['id']}: ревизия датасета в записи и в _raw различается")
        if record["statement"] != row["prompt"].strip():
            problems.append(f"{record['id']}: условие отличается от исходного")
        if record["tests"] != row["test_list"]:
            problems.append(f"{record['id']}: тесты отличаются от исходных")
        if record["test_imports"] != (row.get("test_imports") or []):
            problems.append(f"{record['id']}: test_imports отличаются от исходных")
        if record["reference_solution"] != row["code"]:
            problems.append(f"{record['id']}: эталонное решение отличается от исходного")
        reason = mbpp_static_reason(row)
        if reason:
            problems.append(f"{record['id']}: не проходит статическую отбраковку ({reason})")
    return not problems, problems


def check_code_runs(records):
    problems = []
    for record in records:
        tests, imports = record["tests"], record["test_imports"]
        result = run_solution(record["reference_solution"], tests, imports)
        if not result["passed"]:
            problems.append(f"{record['id']}: эталон не прошёл тесты ({result['status']})")
        if run_solution(stub_for(record["tests"], record["reference_solution"]),
                        tests, imports)["passed"]:
            problems.append(f"{record['id']}: заглушка, возвращающая None, прошла тесты")
    return not problems, problems


def check_code_independent(code_records):
    problems = []
    for record in code_records:
        task_id = record["id"]
        review = review_record(record)
        if review is None:
            problems.append(f"{task_id}: нет независимого решения, задача не проверена")
            continue
        if not review["mine"]:
            problems.append(f"{task_id}: независимое решение по условию проваливает тесты")
        for label, passes in review["readings"].items():
            if not passes:
                problems.append(f"{task_id}: другое прочтение («{label}») проваливает тесты")
        if review["agree"] != SAMPLES:
            problems.append(f"{task_id}: эталон расходится с независимым решением на "
                            f"{SAMPLES - review['agree']} входах из {SAMPLES}: {review['mismatches'][:1]}")
    return not problems, problems


def check_qa_against_raw(records):
    raw, rows = load_raw("mmlu", "row_idx")
    problems = []
    for record in records:
        row = rows[record["source"]["row_idx"]]
        answer = int(row["answer"])
        if record["source"]["revision"] != raw["revision"]:
            problems.append(f"{record['id']}: ревизия датасета в записи и в _raw различается")
        if record["question"] != row["question"].strip():
            problems.append(f"{record['id']}: вопрос отличается от исходного")
        if record["choices"] != row["choices"]:
            problems.append(f"{record['id']}: варианты отличаются от исходных")
        if record["expected"] != {"answer": LETTERS[answer]}:
            problems.append(f"{record['id']}: эталонный ответ не совпадает с полем answer")
        if record["answer_text"] != row["choices"][answer]:
            problems.append(f"{record['id']}: текст правильного варианта не совпадает")
        if record["subject"] != row["subject"]:
            problems.append(f"{record['id']}: предмет не совпадает")
    per_subject = Counter(record["subject"] for record in records)
    if len(per_subject) != SUBJECTS_USED:
        problems.append(f"предметов {len(per_subject)}, ожидалось {SUBJECTS_USED}")
    doubled = sum(1 for count in per_subject.values() if count == 2)
    if doubled != SUBJECTS_WITH_TWO:
        problems.append(f"предметов с двумя вопросами {doubled}, ожидалось {SUBJECTS_WITH_TWO}")
    if any(count not in (1, 2) for count in per_subject.values()):
        problems.append("есть предмет с числом вопросов, отличным от 1 или 2")
    if "moral_scenarios" in per_subject:
        problems.append("попал исключённый предмет moral_scenarios")
    return not problems, problems


def check_report(out_dir, code_records, qa_records):
    report = json.loads((out_dir / "selection_report.json").read_text(encoding="utf-8"))
    problems = []
    if report["counts"] != {"kod": len(code_records), "obschie-voprosy": len(qa_records)}:
        problems.append("counts в отчёте не совпадает с числом записей")
    if report["mbpp"]["selected_task_ids"] != [r["source"]["task_id"] for r in code_records]:
        problems.append("список выбранных task_id в отчёте не совпадает с kod.jsonl")
    if report["mmlu"]["selected"] != [
            {"number": r["number"], "row_idx": r["source"]["row_idx"], "subject": r["subject"]}
            for r in qa_records]:
        problems.append("список выбранных row_idx в отчёте не совпадает с obschie-voprosy.jsonl")
    tokens = report.get("prompt_tokens") or {}
    if not tokens:
        problems.append("в отчёте нет данных о длине промптов в токенах")
    for name, stats in tokens.items():
        if not stats["fits_max_input_tokens"] or stats["max"] > MAX_INPUT_TOKENS:
            problems.append(f"{name}: максимальная длина входа {stats['max']} больше лимита "
                            f"{MAX_INPUT_TOKENS}")
    caveat_code = {note["task_id"] for note in report["mbpp"].get("kept_with_caveats", [])}
    if not caveat_code <= {record["source"]["task_id"] for record in code_records}:
        problems.append("kod: оговорки в отчёте ссылаются на задачи вне набора")
    caveat_qa = {note["row_idx"] for note in report["mmlu"].get("kept_with_caveats", [])}
    if not caveat_qa <= {record["source"]["row_idx"] for record in qa_records}:
        problems.append("obschie-voprosy: оговорки в отчёте ссылаются на вопросы вне набора")
    return not problems, problems


def check_rebuild(out_dir):
    with tempfile.TemporaryDirectory() as tmp:
        run = subprocess.run(
            [sys.executable, "-I", str(BUILD_DIR / "build_task_sets.py"),
             "--out", tmp, "--no-tokens"],
            capture_output=True, cwd=str(BUILD_DIR.parent.parent),
        )
        if run.returncode != 0:
            stderr = run.stderr.decode("utf-8", errors="replace").strip()[-400:]
            return False, [f"пересборка из _raw завершилась с ошибкой: {stderr}"]
        different = [name for name in OUTPUT_FILES if sha256(Path(tmp) / name) != sha256(out_dir / name)]
    return not different, [f"после пересборки файл отличается: {name}" for name in different]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-rebuild", action="store_true",
                        help="skip the slow rebuild comparison")
    args = parser.parse_args()
    out_dir = BUILD_DIR.parent
    code_records = read_records(out_dir / "kod.jsonl")
    qa_records = read_records(out_dir / "obschie-voprosy.jsonl")

    checks = [
        ("Записи JSONL: по 75, номера и id", lambda: check_records(
            {"kod.jsonl": code_records, "obschie-voprosy.jsonl": qa_records})),
        ("kod.md: заголовки и тексты задач", lambda: check_markdown(
            out_dir / "kod.md", code_records, "statement")),
        ("obschie-voprosy.md: заголовки и тексты задач", lambda: check_markdown(
            out_dir / "obschie-voprosy.md", qa_records, "question")),
        ("Код: записи совпадают с исходными строками", lambda: check_code_against_raw(code_records)),
        ("Вопросы: записи совпадают с исходными строками", lambda: check_qa_against_raw(qa_records)),
        ("Код: эталоны проходят, заглушки проваливают", lambda: check_code_runs(code_records)),
        ("Код: независимые решения проходят тесты и совпадают с эталоном",
         lambda: check_code_independent(code_records)),
        ("Отчёт отбора и длина промптов", lambda: check_report(out_dir, code_records, qa_records)),
    ]
    if not args.skip_rebuild:
        checks.append(("Пересборка из _raw даёт те же файлы", lambda: check_rebuild(out_dir)))

    failed = 0
    for title, check in checks:
        ok, problems = check()
        failed += not ok
        print(f"[{'OK' if ok else 'FAIL'}] {title}", flush=True)
        for problem in problems:
            print(f"       - {problem}")
    print(f"\nПроверок: {len(checks)}, провалено: {failed}.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
