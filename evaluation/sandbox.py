"""Run MBPP assertions only in fresh WASI instances, never in host Python."""
from contextlib import contextmanager
import hashlib
from importlib.metadata import version
import io
import multiprocessing
from pathlib import Path
import tempfile
from zipfile import ZipFile

ARCHIVE = Path(__file__).parent / ".local/python-3.14.11-wasi_sdk-24.zip"
SETTINGS = {
    "python": "3.14.11-wasi_sdk-24",
    "sha256": "b14b2a33a64ab8b48cc21ab0fcc87d6164de8b60edb174d75a031ccea5112a81",
    "wasmtime": "51.0.0",
    "memory_bytes": 128 * 1024**2,
    "default": {"fuel": 8_000_000_000, "timeout_s": 2},
    # Reference enumerates divisors up to 9999 (~80 billion fuel).
    "overrides": {"mbpp-123:2": {"fuel": 120_000_000_000, "timeout_s": 15}},
}

# This fixed bootstrap is passed to python.wasm as -c. Model code is a
# separate argument. Early exits and exceptions must not count as a pass.
GUEST = """
import os, sys
namespace = {"__name__": "__main__"}
program, test = sys.argv[1:]
sys.argv = ["solution.py"]
try:
    exec(program, namespace)
    exec(test, namespace)
except (MemoryError, ImportError, NotImplementedError):
    raise SystemExit(72)
except BaseException:
    raise SystemExit(1)
os.write(1, b"assertion passed")
raise SystemExit(73)
"""


def load_archive():
    if not ARCHIVE.is_file():
        raise FileNotFoundError(f"Missing {ARCHIVE.name}. See evaluation/README.md")
    raw = ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SETTINGS["sha256"]:
        raise ValueError(f"Checksum mismatch: {ARCHIVE.name}")
    return ZipFile(io.BytesIO(raw))


def worker(pipe, lib):
    import wasmtime as wasm

    config = wasm.Config()
    config.consume_fuel = True
    engine = wasm.Engine(config)
    linker = wasm.Linker(engine)
    linker.define_wasi()
    with load_archive() as archive:
        module = wasm.Module(engine, archive.read("python.wasm"))

    def invoke(program, test, fuel):
        with wasm.Store(engine) as store:
            store.set_fuel(fuel)
            store.set_limits(memory_size=SETTINGS["memory_bytes"])
            # A bare process exit, even with status 73, is insufficient.
            # Discard model output and keep only a completion flag.
            completed = False

            def output(chunk):
                nonlocal completed
                if chunk == b"assertion passed":
                    completed = True

            wasi = wasm.WasiConfig()
            wasi.stdout_custom = output
            # No inherited stdio, environment, sockets or working directory.
            wasi.env = [("PYTHONHOME", "/"), ("PYTHONHASHSEED", "42")]
            wasi.argv = ["/python", "-PSB", "-c", GUEST, program, test]
            wasi.preopen_dir(lib, "/lib", fs_mutable=False)
            store.set_wasi(wasi)
            instance = linker.instantiate(store, module)
            try:
                instance.exports(store)["_start"](store)
            except wasm.ExitTrap as exc:
                if exc.code == 72:
                    return "environment"
                return "pass" if completed and exc.code == 73 else "fail"
            except wasm.Trap as exc:
                if exc.trap_code == wasm.TrapCode.OUT_OF_FUEL:
                    return "limit"
                return "trap"
            return "fail"

    with pipe:
        status = invoke("import array, cmath, collections, math, re", "assert __debug__",
                        SETTINGS["default"]["fuel"])
        if status != "pass":
            raise RuntimeError("CPython WASI self-test failed")
        pipe.send("ready")
        while (request := pipe.recv()) is not None:
            pipe.send(invoke(*request))


class Sandbox:
    """Reuse compiled bytecode. A separate process bounds blocking WASI calls."""

    def __init__(self, lib):
        self.lib = lib
        self.process = None

    def close(self, graceful=False):
        if self.process is None:
            return
        if graceful and self.process.is_alive():
            try:
                self.pipe.send(None)
                self.process.join(1)
            except BrokenPipeError:
                pass
        self.pipe.close()
        if self.process.is_alive():
            self.process.kill()
        self.process.join()
        self.process.close()
        self.process = None

    def start(self):
        context = multiprocessing.get_context("spawn")
        self.pipe, child = context.Pipe()
        self.process = context.Process(target=worker, args=(child, self.lib), daemon=True)
        self.process.start()
        child.close()
        if not self.pipe.poll(60) or self.pipe.recv() != "ready":
            raise RuntimeError("WASI worker startup failed")

    def check(self, program, test, key=None):
        limits = SETTINGS["overrides"].get(key, SETTINGS["default"])
        if "\x00" in program:
            return "fail"
        if self.process is None:
            self.start()
        self.pipe.send((program, test, limits["fuel"]))
        if self.pipe.poll(limits["timeout_s"]):
            return self.pipe.recv()
        self.close()
        return "limit"


@contextmanager
def sandbox():
    if version("wasmtime") != SETTINGS["wasmtime"]:
        raise RuntimeError("Install evaluation/requirements.txt")
    with tempfile.TemporaryDirectory() as root:
        with load_archive() as archive:
            for name in archive.namelist():
                if name.startswith("lib/"):
                    archive.extract(name, root)
        runner = Sandbox(str(Path(root) / "lib"))
        try:
            runner.start()
            yield runner
        finally:
            runner.close(graceful=True)


def run_tests(runner, task, code):
    program = "\n".join([*task["test_imports"], code])
    return [runner.check(program, test, f"{task['id']}:{i}")
            for i, test in enumerate(task["tests"], 1)]
