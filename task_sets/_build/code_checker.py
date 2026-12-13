"""Run a Python solution against assert-based tests in a separate process.

Stand usage:
    from code_checker import run_solution
    result = run_solution(model_code, task["tests"], task["test_imports"])
    result["passed"]

Command line:
    python -I code_checker.py kod.jsonl           every reference_solution must pass
    python -I code_checker.py kod.jsonl --stub    a stub returning None must fail

The code runs in a child process with a timeout. That isolates the calling script
from crashes and hangs; it is not a security sandbox against hostile code.
"""

import argparse
import ast
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import warnings

TIMEOUT_SECONDS = 10.0

# The child reads the program from stdin; nothing is written next to the data.
RUNNER = (
    "import sys\n"
    "program = sys.stdin.buffer.read().decode('utf-8')\n"
    "namespace = {'__name__': '__main__'}\n"
    "try:\n"
    "    exec(compile(program, '<solution>', 'exec'), namespace, namespace)\n"
    "except BaseException as error:\n"
    "    sys.stderr.write('%s: %s\\n' % (type(error).__name__, error))\n"
    "    sys.exit(1)\n"
    "sys.exit(0)\n"
)

FENCE = re.compile(r"```[a-zA-Z0-9_+.-]*[ \t]*\r?\n(.*?)(?:```|$)", re.S)


def strip_code_fences(answer):
    """Return the first fenced block of the answer, or the whole answer if there is none."""
    match = FENCE.search(answer)
    return match.group(1) if match else answer


def import_statements(test_imports=()):
    """Return one import line per entry; entries are full statements or bare module names."""
    lines = []
    for entry in test_imports:
        statement = entry.strip().rstrip(";")
        if not statement.startswith(("import ", "from ")):
            statement = f"import {statement}"
        lines.append(statement)
    return lines


def build_program(code, tests, test_imports=()):
    lines = import_statements(test_imports)
    lines.append(code.rstrip())
    lines.extend(tests)
    return "\n".join(lines) + "\n"


def run_solution(code, tests, test_imports=(), timeout=TIMEOUT_SECONDS):
    """Run imports + code + tests in one child process and report whether all tests pass."""
    program = build_program(code, tests, test_imports)
    with tempfile.TemporaryDirectory() as workdir:
        try:
            run = subprocess.run(
                [sys.executable, "-I", "-c", RUNNER], input=program.encode("utf-8"),
                capture_output=True, timeout=timeout, cwd=workdir,
            )
        except subprocess.TimeoutExpired:
            return {"passed": False, "status": "timeout", "detail": f"more than {timeout:g} s"}
    if run.returncode == 0:
        return {"passed": True, "status": "ok", "detail": ""}
    stderr = run.stderr.decode("utf-8", errors="replace").strip()
    last_line = stderr.splitlines()[-1] if stderr else ""
    if last_line.startswith("SyntaxError"):
        status = "syntax_error"
    elif last_line.startswith(("AssertionError", "NameError", "TypeError")):
        status = "tests_failed"
    else:
        status = "error"
    return {"passed": False, "status": status, "detail": stderr[-400:]}


def defined_names(code):
    """Return the functions and classes that the solution defines at top level."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return []
    return [node.name for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]


def tested_function_name(tests, code):
    """Return the first name defined by the solution that a test calls, or None."""
    for name in defined_names(code):
        # Not an attribute call such as math.isclose and not a tail of a longer name.
        if re.search(r"(?<![\w.])" + re.escape(name) + r"\s*\(", "\n".join(tests)):
            return name
    return None


def stub_for(tests, code):
    """Return a wrong solution: the tested function accepts any arguments and returns None."""
    name = tested_function_name(tests, code)
    if name is None:
        return None
    return f"def {name}(*args, **kwargs):\n    return None\n"


def read_records(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def wrong_records(records, use_stub=False):
    """Return (id, result) for records whose outcome differs from the expected one."""
    wrong = []
    for record in records:
        code = (stub_for(record["tests"], record["reference_solution"])
                if use_stub else record["reference_solution"])
        result = run_solution(code, record["tests"], record.get("test_imports", []))
        if result["passed"] == use_stub:
            wrong.append((record["id"], result))
    return wrong


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("jsonl", type=Path)
    parser.add_argument("--stub", action="store_true",
                        help="run a None-returning stub instead of the solution; it must fail")
    args = parser.parse_args()
    records = read_records(args.jsonl)
    wrong = wrong_records(records, args.stub)
    expected = "должны провалить тесты" if args.stub else "должны пройти тесты"
    print(f"Задач: {len(records)}, {expected}, ошибок: {len(wrong)}")
    for task_id, result in wrong:
        print(f"  {task_id}: {result['status']} {result['detail'][-160:]}")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
