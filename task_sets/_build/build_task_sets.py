"""Assemble the 75-task code set (MBPP) and the 75-task general question set (MMLU).

    python -I build_task_sets.py --download    fetch the raw rows that are missing, then build
    python -I build_task_sets.py               rebuild from the saved raw rows

An interrupted download resumes from the pages already saved under _raw. To
replace an already downloaded dataset, delete its raw.json first.
Selection uses seed 42 and depends only on properties of the tasks, never on
model answers. Manual exclusions, if any, live in manual_exclusions.json next to
this script and are listed in the report.
"""

import argparse
import ast
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from code_checker import import_statements, run_solution, stub_for, tested_function_name

TASK_SETS_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = TASK_SETS_DIR.parent
RAW_DIRS = {"mbpp": TASK_SETS_DIR / "_raw" / "mbpp", "mmlu": TASK_SETS_DIR / "_raw" / "mmlu"}
MANUAL_EXCLUSIONS = Path(__file__).resolve().parent / "manual_exclusions.json"
MODEL_ID = "Qwen/Qwen3-1.7B"
REVISION = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
MAX_INPUT_TOKENS = 1024

SEED = 42
TASKS_PER_SET = 75
PAGE_SIZE = 100
# The public rows API serves at most 100 rows per request and allows only a few
# requests per minute; a 429 makes the pause between requests longer.
REQUEST_PAUSE_SECONDS = 3.0
MAX_PAUSE_SECONDS = 12.0
RATE_LIMIT_WAIT_SECONDS = 45.0
DOWNLOAD_BUDGET_SECONDS = 2400.0
ROWS_API = "https://datasets-server.huggingface.co/rows"

SOURCES = {
    "mbpp": {"dataset": "google-research-datasets/mbpp", "config": "sanitized", "split": "test",
             "license": "CC-BY-4.0"},
    "mmlu": {"dataset": "cais/mmlu", "config": "all", "split": "test", "license": "MIT"},
}

MBPP_INSTRUCTION = (
    "Write a Python function that solves the task below. Your code must pass all "
    "the tests listed with it. Return only Python code, without explanations and "
    "without Markdown."
)
MMLU_INSTRUCTION = (
    "Answer the multiple-choice question below. Choose exactly one option. "
    'Return only JSON without explanations and without Markdown: {"answer": "<letter>"}.'
)
LETTERS = "ABCD"

MMLU_EXCLUDED_SUBJECTS = {
    "moral_scenarios": "в одном вопросе две ситуации, и оценивается моральное суждение, а не знание",
}
# Modules that read the clock, the environment or a file, or that are unpredictable.
RISKY_MODULES = {
    "random", "secrets", "uuid", "time", "datetime", "os", "sys", "io", "pathlib", "shutil",
    "tempfile", "glob", "subprocess", "threading", "multiprocessing", "socket", "ssl", "http",
    "urllib", "sqlite3", "ctypes", "signal", "builtins", "importlib", "inspect", "asyncio",
    "atexit", "locale",
}
BANNED_CALL = re.compile(r"\b(input|eval|exec|open|compile|__import__|breakpoint|exit|quit)\s*\(")


# --- downloading and loading -------------------------------------------------

def fetch_json(url, state, budget_seconds=60.0):
    started = time.monotonic()
    while True:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "nir-task-sets/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            if time.monotonic() - started > budget_seconds:
                raise SystemExit(
                    "Публичный API продолжает отвечать 429. Запусти скрипт ещё раз: "
                    "скачанные страницы сохранены, загрузка продолжится с них.")
            state["pause"] = min(state["pause"] * 1.5, MAX_PAUSE_SECONDS)
            print(f"  API отвечает 429 (лимит частоты): ожидание {RATE_LIMIT_WAIT_SECONDS:.0f} с, "
                  f"пауза между запросами увеличена до {state['pause']:.1f} с", flush=True)
            time.sleep(RATE_LIMIT_WAIT_SECONDS)
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            if time.monotonic() - started > budget_seconds:
                raise
            print(f"  сеть недоступна ({error}); повтор через 5 с", flush=True)
            time.sleep(5)
        else:
            time.sleep(state["pause"])
            return payload


def rows_url(source, offset):
    query = urllib.parse.urlencode({
        "dataset": source["dataset"], "config": source["config"], "split": source["split"],
        "offset": offset, "length": PAGE_SIZE,
    })
    return f"{ROWS_API}?{query}"


def save_page(path, page):
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(page, ensure_ascii=False, separators=(",", ":")) + "\n")


def download_rows(name, source, state):
    pages_path = RAW_DIRS[name] / "pages.jsonl"
    pages = {}
    if pages_path.exists():
        for line in pages_path.read_text(encoding="utf-8").splitlines():
            page = json.loads(line)
            pages[page["offset"]] = page
        print(f"  продолжаю после перерыва: сохранено страниц {len(pages)}", flush=True)
    if not pages:
        revision = fetch_json(
            f"https://huggingface.co/api/datasets/{source['dataset']}",
            state, DOWNLOAD_BUDGET_SECONDS)["sha"]
        first = fetch_json(rows_url(source, 0), state, DOWNLOAD_BUDGET_SECONDS)
        pages[0] = {"offset": 0, "num_rows_total": first["num_rows_total"],
                    "revision": revision, "rows": first["rows"]}
        save_page(pages_path, pages[0])
    total = pages[0]["num_rows_total"]
    while sum(len(page["rows"]) for page in pages.values()) < total:
        offset = sum(len(page["rows"]) for page in pages.values())
        page = fetch_json(rows_url(source, offset), state, DOWNLOAD_BUDGET_SECONDS)
        pages[offset] = {"offset": offset, "num_rows_total": page["num_rows_total"],
                         "rows": page["rows"]}
        save_page(pages_path, pages[offset])
        done = offset + len(page["rows"])
        if done % 1000 == 0 or done == total:
            print(f"  строк получено: {done} из {total}", flush=True)
    rows = []
    for offset in sorted(pages):
        rows.extend(pages[offset]["rows"])
    if [item["row_idx"] for item in rows] != list(range(total)):
        raise RuntimeError(f"Получено {len(rows)} строк, ожидалось {total}; нумерация row_idx с пропусками.")
    pages_path.unlink()
    return pages[0]["revision"], rows


def download_all():
    state = {"pause": REQUEST_PAUSE_SECONDS}
    for name, source in SOURCES.items():
        if (RAW_DIRS[name] / "raw.json").exists():
            print(f"{source['dataset']} уже скачан, использую сохранённые строки.", flush=True)
            continue
        print(f"Скачиваю {source['dataset']} ({source['config']}/{source['split']})...", flush=True)
        started = time.time()
        RAW_DIRS[name].mkdir(parents=True, exist_ok=True)
        revision, rows = download_rows(name, source, state)
        path = RAW_DIRS[name] / "raw.json"
        path.write_text(
            json.dumps({"source": source, "revision": revision, "rows": rows},
                       ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        print(f"  готово: строк {len(rows)}, ревизия {revision[:12]}, "
              f"{time.time() - started:.0f} с, {path.stat().st_size / 2**20:.1f} МБ", flush=True)


def load_raw(name):
    path = RAW_DIRS[name] / "raw.json"
    if not path.exists():
        raise SystemExit(f"Нет файла {path}. Сначала запусти скрипт с ключом --download.")
    raw_bytes = path.read_bytes()
    return json.loads(raw_bytes.decode("utf-8")), hashlib.sha256(raw_bytes).hexdigest()


def load_manual_exclusions():
    if not MANUAL_EXCLUSIONS.exists():
        return {"mbpp": {}, "mmlu": {}, "review_notes": {}}
    data = json.loads(MANUAL_EXCLUSIONS.read_text(encoding="utf-8"))
    return {
        "mbpp": {int(item["task_id"]): item["reason"] for item in data.get("mbpp", [])},
        "mmlu": {int(item["row_idx"]): item["reason"] for item in data.get("mmlu", [])},
        # Tasks that stay in the sets although the reviewer has a caveat about them.
        "review_notes": data.get("review_notes", {}),
    }


# --- code set (MBPP) ---------------------------------------------------------

def mentioned_modules(tree):
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module.split(".")[0])
    return modules


def mbpp_static_reason(row):
    code, tests = row["code"], row["test_list"]
    if not code.strip() or not tests:
        return "no_code_or_tests"
    if any(not test.strip().startswith("assert ") for test in tests):
        return "test_is_not_assert"
    with warnings.catch_warnings():
        # Some reference solutions keep invalid escape sequences; Python 3.12+ only warns.
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return "reference_syntax_error"
        # Test imports are full statements such as "import math".
        modules = [name for statement in import_statements(row.get("test_imports") or [])
                   for name in mentioned_modules(ast.parse(statement))]
    modules += mentioned_modules(tree)
    outside = sorted(set(modules) - set(sys.stdlib_module_names))
    if outside:
        return "non_stdlib_import: " + ",".join(outside)
    risky = sorted(set(modules) & RISKY_MODULES)
    if risky:
        return "clock_environment_or_random_module: " + ",".join(risky)
    banned = sorted({match.group(1) for match in BANNED_CALL.finditer(code + "\n" + "\n".join(tests))})
    if banned:
        return "unsafe_call: " + ",".join(banned)
    return None


def mbpp_exclusion_reason(row):
    reason = mbpp_static_reason(row)
    if reason:
        return reason
    code, tests, imports = row["code"], row["test_list"], row.get("test_imports") or []
    first = run_solution(code, tests, imports)
    if not first["passed"]:
        return f"reference_fails_tests ({first['status']})"
    if not run_solution(code, tests, imports)["passed"]:
        return "reference_unstable_between_runs"
    stub = stub_for(tests, code)
    if stub is None:
        return "tests_call_no_function_of_the_solution"
    if run_solution(stub, tests, imports)["passed"]:
        return "tests_pass_with_wrong_stub"
    return None


def short_title(text, limit=90):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def select_mbpp(raw, raw_sha256, manual, seed):
    source = SOURCES["mbpp"]
    rows = sorted(raw["rows"], key=lambda item: item["row"]["task_id"])
    excluded = []
    for number, item in enumerate(rows, start=1):
        row = item["row"]
        if row["task_id"] in manual:
            reason = "manual_review: " + manual[row["task_id"]]
        else:
            reason = mbpp_exclusion_reason(row)
        if reason:
            excluded.append({"task_id": row["task_id"], "reason": reason})
        if number % 50 == 0:
            print(f"  проверено задач MBPP: {number} из {len(rows)}", flush=True)
    # A seeded order of the whole split: a task dropped later is replaced by the next eligible one.
    order = random.Random(seed).sample(rows, len(rows))
    excluded_ids = {item["task_id"] for item in excluded}
    kept_in_order = [item for item in order if item["row"]["task_id"] not in excluded_ids]
    chosen = sorted(kept_in_order[:TASKS_PER_SET], key=lambda item: item["row"]["task_id"])
    if len(chosen) != TASKS_PER_SET:
        raise RuntimeError(f"Допустимых задач {len(kept_in_order)}, ожидалось не меньше {TASKS_PER_SET}.")
    provenance = {"dataset": source["dataset"], "revision": raw["revision"],
                  "config": source["config"], "split": source["split"], "license": source["license"]}
    records = []
    for index, item in enumerate(chosen, start=1):
        row = item["row"]
        tests = row["test_list"]
        task_text = f"Task: {row['prompt'].strip()}\n\nTests:\n" + "\n".join(tests)
        records.append({
            "number": index,
            "id": f"mbpp-{row['task_id']:03d}",
            "type": "code",
            "source": {**provenance, "task_id": row["task_id"]},
            "title": short_title(row["prompt"]),
            "instruction": MBPP_INSTRUCTION,
            "task_text": task_text,
            "prompt": MBPP_INSTRUCTION + "\n\n" + task_text,
            "statement": row["prompt"].strip(),
            "tests": tests,
            "test_imports": row.get("test_imports") or [],
            "reference_solution": row["code"],
        })
    report = {
        "source": provenance,
        "raw_file_sha256": raw_sha256,
        "rows_in_split": len(rows),
        "eligible_after_checks": len(kept_in_order),
        "excluded": excluded,
        "exclusion_summary": dict(Counter(
            item["reason"].split(" (")[0].split(":")[0] for item in excluded)),
        "manual_exclusions": [{"task_id": task_id, "reason": manual[task_id]}
                              for task_id in sorted(manual) if task_id in excluded_ids],
        "automatic_exclusion_count": sum(1 for item in excluded if item["task_id"] not in manual),
        # Tasks that fail the checks are skipped; the set is the first 75 of this order.
        "eligible_in_seed_order": [item["row"]["task_id"] for item in kept_in_order],
        "selected_task_ids": [record["source"]["task_id"] for record in records],
        "tested_functions": {
            record["id"]: tested_function_name(record["tests"], record["reference_solution"])
            for record in records},
        "unused_manual_exclusions": sorted(
            set(manual) - {item["row"]["task_id"] for item in rows}),
    }
    return records, report


# --- general question set (MMLU) ---------------------------------------------

def mmlu_row_problem(item):
    if item.get("truncated_cells"):
        return "truncated_cell: " + ",".join(item["truncated_cells"])
    row = item["row"]
    if len(row["choices"]) != 4:
        return "choice_count_is_not_4"
    if row["answer"] not in range(len(LETTERS)):
        return "answer_index_out_of_range"
    if not row["question"].strip() or any(not choice.strip() for choice in row["choices"]):
        return "empty_question_or_choice"
    return None


def select_mmlu(raw, raw_sha256, manual, seed):
    source = SOURCES["mmlu"]
    by_subject = defaultdict(list)
    for item in raw["rows"]:
        by_subject[item["row"]["subject"]].append(item)
    subjects = sorted(set(by_subject) - set(MMLU_EXCLUDED_SUBJECTS))
    with_two_count = TASKS_PER_SET - len(subjects)
    rng = random.Random(seed)
    with_two = set(rng.sample(subjects, with_two_count))
    chosen, skipped = [], []
    for subject in subjects:
        wanted = 2 if subject in with_two else 1
        order = rng.sample(range(len(by_subject[subject])), len(by_subject[subject]))
        taken = 0
        for index in order:
            item = by_subject[subject][index]
            row_idx = item["row_idx"]
            if row_idx in manual:
                problem = "manual_review: " + manual[row_idx]
            else:
                problem = mmlu_row_problem(item)
            if problem:
                skipped.append({"row_idx": row_idx, "subject": subject, "reason": problem})
                continue
            chosen.append(item)
            taken += 1
            if taken == wanted:
                break
        if taken < wanted:
            raise RuntimeError(f"В предмете {subject} не удалось выбрать {wanted} вопросов.")
    if len(chosen) != TASKS_PER_SET:
        raise RuntimeError(f"Выбрано {len(chosen)} вопросов, ожидалось {TASKS_PER_SET}.")
    provenance = {"dataset": source["dataset"], "revision": raw["revision"],
                  "config": source["config"], "split": source["split"], "license": source["license"]}
    records = []
    for index, item in enumerate(chosen, start=1):
        row = item["row"]
        answer = int(row["answer"])
        options = "\n".join(f"{letter}. {choice}" for letter, choice in zip(LETTERS, row["choices"]))
        task_text = f"Question: {row['question'].strip()}\n{options}"
        records.append({
            "number": index,
            "id": f"mmlu-{item['row_idx']:05d}",
            "type": "general_qa",
            "source": {**provenance, "row_idx": item["row_idx"]},
            "subject": row["subject"],
            "title": row["subject"],
            "instruction": MMLU_INSTRUCTION,
            "task_text": task_text,
            "prompt": MMLU_INSTRUCTION + "\n\n" + task_text,
            "question": row["question"].strip(),
            "choices": row["choices"],
            "expected": {"answer": LETTERS[answer]},
            "answer_text": row["choices"][answer],
        })
    report = {
        "source": provenance,
        "raw_file_sha256": raw_sha256,
        "rows_in_split": len(raw["rows"]),
        "excluded_subjects": [
            {"subject": name, "reason": MMLU_EXCLUDED_SUBJECTS[name]}
            for name in sorted(set(by_subject) & set(MMLU_EXCLUDED_SUBJECTS))],
        "subjects_used": len(subjects),
        "subjects_with_two_questions": sorted(with_two),
        "skipped_candidates": skipped,
        "manual_exclusions": [{"row_idx": item["row_idx"], "subject": item["subject"],
                               "reason": manual[item["row_idx"]]}
                              for item in skipped if item["row_idx"] in manual],
        "selected": [{"number": record["number"], "row_idx": record["source"]["row_idx"],
                      "subject": record["subject"]} for record in records],
        "unused_manual_exclusions": sorted(
            set(manual) - {item["row_idx"] for item in raw["rows"]}),
    }
    return records, report


# --- output ------------------------------------------------------------------

def dump_jsonl(records):
    return "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records)


def write_text(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def code_markdown(records, report):
    parts = [
        "# Код", "",
        f"Источник: MBPP (Mostly Basic Python Problems; Austin et al., 2021, Google Research), "
        f"конфигурация `{report['source']['config']}`, сплит `{report['source']['split']}`, "
        f"ревизия `{report['source']['revision'][:12]}`, лицензия {report['source']['license']}. "
        "Условия задач и эталонные решения приведены как в датасете, на языке оригинала.", "",
        f"Отбор: seed {SEED}; {len(records)} случайных задач из "
        f"{report['eligible_after_checks']}, прошедших отбраковку из {report['rows_in_split']}. "
        f"Из них отброшено по автоматическим критериям: {report['automatic_exclusion_count']}, "
        f"по ручной проверке: {len(report['manual_exclusions'])}. Ответы модели при отборе "
        "не использовались. Критерии и списки ID — в `selection_report.json`.", "",
    ]
    for record in records:
        parts += [
            f"## Задача {record['number']:02d}. {record['title']}", "",
            "**Задание**", "",
            record["instruction"], "",
            f"Task: {record['statement']}", "",
            "Tests:", "",
            "```python",
            "\n".join(record["tests"]),
            "```", "",
            "**Ответ**", "",
            "```python",
            record["reference_solution"].rstrip(),
            "```", "",
            f"Источник: MBPP `{report['source']['config']}/{report['source']['split']}`, "
            f"task_id {record['source']['task_id']}, идентификатор `{record['id']}`"
            + (f", импорты для тестов: {'; '.join(record['test_imports'])}." if record["test_imports"] else "."),
            "",
        ]
    return "\n".join(parts).rstrip() + "\n"


def qa_markdown(records, report):
    parts = [
        "# Общие вопросы", "",
        "Источник: MMLU (Massive Multitask Language Understanding; Hendrycks et al., 2021), "
        f"тестовый сплит, ревизия `{report['source']['revision'][:12]}`, лицензия "
        f"{report['source']['license']}. Вопросы и варианты ответов приведены как в датасете, "
        "на языке оригинала.", "",
        f"Отбор: seed {SEED}; по одному случайному вопросу из каждого из {report['subjects_used']} "
        "предметов и ещё по одному из "
        f"{len(report['subjects_with_two_questions'])} предметов. "
        f"Заменено после ручной проверки: {len(report['manual_exclusions'])}. "
        "Ответы модели при отборе не использовались. Исключённый предмет: "
        + ", ".join(f"`{item['subject']}`" for item in report["excluded_subjects"])
        + " (" + "; ".join(item["reason"] for item in report["excluded_subjects"]) + "). "
        "Причины замен — в `selection_report.json`.", "",
    ]
    for record in records:
        parts += [
            f"## Задача {record['number']:02d}. {record['title']}", "",
            "**Задание**", "",
            record["instruction"], "",
            f"Question: {record['question']}", "",
            "\n".join(f"{letter}. {choice}" for letter, choice in zip(LETTERS, record["choices"])),
            "",
            "**Ответ**", "",
            f"- Правильный вариант: **{record['expected']['answer']}** — {record['answer_text']}",
            f"- Эталон для стенда: `{{\"answer\": \"{record['expected']['answer']}\"}}`", "",
            f"Источник: MMLU `{report['source']['config']}/{report['source']['split']}`, "
            f"row_idx {record['source']['row_idx']}, предмет `{record['subject']}`, "
            f"идентификатор `{record['id']}`.", "",
        ]
    return "\n".join(parts).rstrip() + "\n"


def token_stats(prompts):
    # Same chat template and revision as run_qwen.py and pilot_qwen.py.
    os.environ["HF_HOME"] = str(PROJECT_DIR / "hf_cache")
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    counts = []
    for prompt in prompts:
        text = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}], tokenize=False,
            add_generation_prompt=True, enable_thinking=False,
        )
        counts.append(len(tokenizer(text)["input_ids"]))
    return {
        "model": MODEL_ID, "revision": REVISION,
        "min": min(counts), "median": statistics.median(counts), "max": max(counts),
        "max_input_tokens_in_pilot": MAX_INPUT_TOKENS,
        "fits_max_input_tokens": max(counts) <= MAX_INPUT_TOKENS,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true",
                        help="fetch the raw rows from the Hugging Face API before building")
    parser.add_argument("--out", type=Path, default=TASK_SETS_DIR)
    parser.add_argument("--no-tokens", action="store_true", help="skip the prompt token count")
    args = parser.parse_args()
    if args.download:
        download_all()

    master = random.Random(SEED)
    mbpp_seed, mmlu_seed = master.getrandbits(32), master.getrandbits(32)
    manual = load_manual_exclusions()
    print("Проверяю задачи MBPP (эталон дважды, затем неверная заглушка)...", flush=True)
    mbpp_raw, mbpp_sha256 = load_raw("mbpp")
    mmlu_raw, mmlu_sha256 = load_raw("mmlu")
    code_records, code_report = select_mbpp(mbpp_raw, mbpp_sha256, manual["mbpp"], mbpp_seed)
    qa_records, qa_report = select_mmlu(mmlu_raw, mmlu_sha256, manual["mmlu"], mmlu_seed)
    # Caveats about tasks that stay in the sets; only tasks present in the sets are listed.
    notes = manual["review_notes"]
    code_report["kept_with_caveats"] = [
        note for note in notes.get("mbpp", [])
        if note["task_id"] in set(code_report["selected_task_ids"])]
    qa_report["kept_with_caveats"] = [
        note for note in notes.get("mmlu", [])
        if note["row_idx"] in {item["row_idx"] for item in qa_report["selected"]}]

    args.out.mkdir(parents=True, exist_ok=True)
    write_text(args.out / "kod.jsonl", dump_jsonl(code_records))
    write_text(args.out / "obschie-voprosy.jsonl", dump_jsonl(qa_records))
    write_text(args.out / "kod.md", code_markdown(code_records, code_report))
    write_text(args.out / "obschie-voprosy.md", qa_markdown(qa_records, qa_report))
    report = {
        "seed": SEED,
        "derived_seeds": {"mbpp": mbpp_seed, "mmlu": mmlu_seed},
        "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "selection_rule": (
            "Only properties of the tasks decide eligibility: the reference solution "
            "must pass its own tests twice, a wrong stub must fail them, and the code must "
            "not use input(), files, non-stdlib or clock/random modules. Model answers are "
            "never used. The sample is drawn with a fixed seed from the eligible tasks."
        ),
        "manual_exclusions_file": (MANUAL_EXCLUSIONS.relative_to(PROJECT_DIR).as_posix()
                                   if MANUAL_EXCLUSIONS.exists() else None),
        "mbpp": code_report,
        "mmlu": qa_report,
        "prompt_tokens": {},
        "counts": {"kod": len(code_records), "obschie-voprosy": len(qa_records)},
    }
    if not args.no_tokens:
        report["prompt_tokens"] = {
            "kod": token_stats([record["prompt"] for record in code_records]),
            "obschie-voprosy": token_stats([record["prompt"] for record in qa_records]),
        }
    write_text(args.out / "selection_report.json",
               json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    print(f"\nКод: {len(code_records)} задач из {code_report['eligible_after_checks']} "
          f"допустимых (всего в сплите {code_report['rows_in_split']}).")
    for reason, count in sorted(code_report["exclusion_summary"].items()):
        print(f"  отброшено, {reason}: {count}")
    print(f"Общие вопросы: {len(qa_records)} из {qa_report['subjects_used']} предметов; "
          f"пропущено кандидатов: {len(qa_report['skipped_candidates'])}.")
    if report["prompt_tokens"]:
        for name, stats in report["prompt_tokens"].items():
            print(f"Токены во входе, {name}: минимум {stats['min']}, медиана "
                  f"{stats['median']}, максимум {stats['max']} (лимит пилота "
                  f"{MAX_INPUT_TOKENS}).")


if __name__ == "__main__":
    main()
