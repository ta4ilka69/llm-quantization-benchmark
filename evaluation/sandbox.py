"""One disposable, offline Docker container per distinct MBPP answer."""
import json
import re
import subprocess
import uuid

# PID 1 supervises a fresh interpreter per assertion. No model output is
# forwarded to the host. A normal early exit (e.g. sys.exit(0)) is no pass.
SUPERVISOR = r'''
import json, subprocess, sys
program, tests = json.load(sys.stdin)
runner = """
import sys
try:
    exec(sys.stdin.read(), {})
except BaseException:
    sys.exit(1)
sys.exit(73)
"""
mask = 0
for i, test in enumerate(tests):
    try:
        child = subprocess.run(
            [sys.executable, "-ISB", "-c", runner],
            input=program + "\n" + test + "\n", text=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
    except subprocess.TimeoutExpired:
        sys.exit(64 + mask)
    if child.returncode == 73:
        mask |= 1 << i
sys.exit(32 + mask)
'''


def image_id(image):
    result = subprocess.check_output(
        ["docker", "image", "inspect", "--format={{.Id}}", image], text=True, timeout=15)
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", result.strip()):
        raise RuntimeError("Cannot pin Docker image")
    return result.strip()


def run_tests(image, task, code):
    tests = task["tests"]
    if not 1 <= len(tests) <= 5:
        raise ValueError("Expected 1–5 assertions")
    name = "mbpp-" + uuid.uuid4().hex
    program = "\n".join([*task["test_imports"], code])
    command = [
        "docker", "run", "--name", name, "--rm", "--pull=never", "-i",
        "--network=none", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--user=65534:65534",
        "--pids-limit=2", "--memory=128m", "--memory-swap=128m", "--cpus=1",
        "--ulimit=nofile=64:64", "--ulimit=core=0", "--log-driver=none",
        "--entrypoint=python3", image, "-ISB", "-c", SUPERVISOR,
    ]
    try:
        result = subprocess.run(command, input=json.dumps([program, tests]).encode(),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        subprocess.run(["docker", "rm", "-f", name], timeout=15, check=True)
        raise
    status, mask = divmod(result.returncode, 32)
    if status not in (1, 2) or mask >= 2 ** len(tests):
        raise RuntimeError(f"{task['id']}: Docker/supervisor failed ({result.returncode})")
    passed = [i + 1 for i in range(len(tests)) if mask & (1 << i)]
    return passed, status == 2
