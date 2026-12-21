"""One loopback-only llama-server process per format and repetition."""
from contextlib import contextmanager
import ctypes
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import threading
import time

import psutil

CONTEXT = 24576
FLAGS = ["--ctx-size", str(CONTEXT), "--parallel", "1", "--n-gpu-layers", "99",
         "--cache-type-k", "f16", "--cache-type-v", "f16", "--flash-attn", "on",
         "--batch-size", "512", "--ubatch-size", "512", "--threads", "8",
         "--threads-batch", "8", "--no-context-shift", "--cache-ram", "0",
         "--no-webui", "--no-warmup", "--fit", "off", "--no-cache-prompt"]
SAMPLE_SECONDS = 0.01


def lifetime_memory(pid, info):
    if sys.platform == "darwin":
        # macOS sys/resource.h, rusage_info_v4: UUID, then 35 uint64 fields.
        usage = (ctypes.c_uint64 * 37)()
        lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        if lib.proc_pid_rusage(pid, 4, ctypes.byref(usage)) != 0:
            raise OSError(ctypes.get_errno(), "proc_pid_rusage")
        return {"lifetime_peak_footprint_bytes": usage[2 + 28]}
    if hasattr(info, "peak_wset"):
        return {"lifetime_peak_working_set_bytes": info.peak_wset}
    return {}


class Client:
    def __init__(self, process, port, key):
        self.process = psutil.Process(process.pid)
        self.port = port
        self.key = key

    def request(self, route, data=None, timeout=1800):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
            body = json.dumps(data, ensure_ascii=False).encode() if data is not None else None
            conn.request("GET" if body is None else "POST", route, body, headers)
            response = conn.getresponse()
            raw = response.read()
            if response.status == 503 and route == "/health":
                return None
            if response.status != 200:
                raise RuntimeError(f"{route} HTTP {response.status}: {raw[:500]!r}")
            return json.loads(raw)
        finally:
            conn.close()

    def measure(self, payload):
        stop = threading.Event()
        peak = self.process.memory_info().rss

        def sample():
            nonlocal peak
            while not stop.wait(SAMPLE_SECONDS):
                peak = max(peak, self.process.memory_info().rss)

        thread = threading.Thread(target=sample)
        thread.start()
        try:
            start = time.perf_counter_ns()
            response = self.request("/completion", payload)
            elapsed = (time.perf_counter_ns() - start) / 1e6
        finally:
            stop.set()
            thread.join()
        info = self.process.memory_info()
        stats = {"wall_ms": elapsed, "peak_rss_bytes": max(peak, info.rss)}
        stats.update(lifetime_memory(self.process.pid, info))
        return response, stats


@contextmanager
def serve(binary: Path, model: Path, log: Path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    key = secrets.token_hex(24)
    args = [binary, "--model", model, "--host", "127.0.0.1", "--port", str(port), *FLAGS]
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_ARG_")}
    env["LLAMA_API_KEY"] = key
    with log.open("xb") as file:
        process = subprocess.Popen(args, stdout=file, stderr=subprocess.STDOUT, env=env)
        try:
            client = Client(process, port, key)
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"llama-server exited, see {log}")
                try:
                    if client.request("/health", timeout=2):
                        break
                except (ConnectionError, TimeoutError):
                    pass
                time.sleep(0.25)
            else:
                raise TimeoutError(f"llama-server startup, see {log}")
            if "offloaded 29/29 layers to GPU" not in log.read_text(encoding="utf-8", errors="replace"):
                raise RuntimeError(f"Expected full Qwen3 GPU offload, see {log}")
            yield client
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
