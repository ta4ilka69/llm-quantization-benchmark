"""Run a controlled three-format comparison. Default input is synthetic."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

import psutil

from prepare import FORMATS, LLAMA_COMMIT, LOCAL, MODELS, REVISION, ROOT, SOURCE, describe, sha256
from prompts import format_prompts
from server import CONTEXT, FLAGS, SAMPLE_SECONDS, serve
from tasks import SETS, chat, digest, load, select

GENERATION = {"temperature": 0.0, "seed": 42, "n_predict": 7168, "stream": False,
              "cache_prompt": False, "return_tokens": True, "samplers": ["temperature"]}
ORDER = [FORMATS[i:] + FORMATS[:i] for i in range(len(FORMATS))]
WARMUP = {"id": "__warmup__", "type": "warmup", "prompt": "Напиши только слово «старт»."}


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def check_models(models):
    manifest = json.loads((models / "manifest.json").read_text(encoding="utf-8"))
    if (manifest["revision"] != REVISION or manifest["llama_commit"] != LLAMA_COMMIT
            or manifest["source_sha256"] != SOURCE or manifest["files"] != describe(models)):
        raise ValueError("Wrong revision, source or GGUF checksum")
    return manifest


def run_task(client, row, fingerprints, generation=GENERATION):
    prompt = chat(row["prompt"])
    tokens = client.request("/tokenize", {
        "content": prompt, "add_special": True, "parse_special": True})["tokens"]
    token_hash = digest(dump(tokens))
    if fingerprints.setdefault(row["id"], token_hash) != token_hash:
        raise ValueError(f"{row['id']}: tokenizer mismatch")
    if len(tokens) + generation["n_predict"] > CONTEXT:
        raise ValueError(f"{row['id']}: {len(tokens)} input tokens, increase context before comparing")
    response, stats = client.measure({**generation, "prompt": tokens})
    timings = response["timings"]
    if (response["truncated"] or response["tokens_evaluated"] != len(tokens)
            or timings["prompt_n"] != len(tokens)):
        raise ValueError(f"{row['id']}: cached or truncated prompt")
    return {"id": row["id"], "type": row["type"], "input_sha256": token_hash,
            "input_tokens": len(tokens), "output_tokens": response["tokens_predicted"],
            "answer": response["content"], "output_ids": response["tokens"],
            "stop_type": response["stop_type"], "timings": timings, **stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--tasks", type=Path, nargs="+", help="JSONL or project Markdown files")
    source.add_argument("--all-sets", action="store_true", help="use all four project datasets")
    source.add_argument("--subset", type=Path, help="ordered project task IDs, one per line")
    parser.add_argument("--prompt-version", choices=["v1", "v2"], help="project datasets only")
    parser.add_argument("--max-tokens", type=int, help="default 7168, synthetic smoke 512")
    parser.add_argument("--models", type=Path, default=MODELS)
    parser.add_argument("--server", type=Path, default=LOCAL / "build/bin/llama-server")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    project = args.all_sets or args.subset is not None
    if args.prompt_version and not project:
        parser.error("--prompt-version requires --subset or --all-sets")
    if args.max_tokens is None:
        args.max_tokens = GENERATION["n_predict"] if project or args.tasks else 512
    if not 0 < args.max_tokens < CONTEXT:
        parser.error("--max-tokens must be positive and smaller than the context")
    generation = dict(GENERATION, n_predict=args.max_tokens)
    rows, sources = load(SETS if project else args.tasks or [])
    if args.subset:
        rows = select(rows, args.subset.read_text(encoding="utf-8-sig").splitlines())
    if project:
        rows = format_prompts(rows, args.prompt_version or "v2")
    if any(row["id"] == WARMUP["id"] for row in rows):
        raise ValueError("Reserved warmup ID")
    server = args.server.resolve()
    version = subprocess.run([server, "--version"], capture_output=True, text=True, check=True)
    build = version.stdout + version.stderr
    if LLAMA_COMMIT[:7] not in build:
        raise ValueError(f"Expected b8155, got {build}")
    manifest = check_models(args.models)
    now = datetime.now(timezone.utc)
    out = args.output or ROOT / "runs" / now.strftime("%Y%m%dT%H%M%SZ")
    out.mkdir(parents=True, exist_ok=False)
    snapshot = "".join(dump(row) + "\n" for row in rows)
    (out / "tasks.jsonl").write_bytes(snapshot.encode())
    config = {
        "started_utc": now.isoformat(), "platform": platform.platform(),
        "cpu": (subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"],
                                        text=True).strip() if sys.platform == "darwin" else platform.processor()), "cores": psutil.cpu_count(logical=False),
        "ram_bytes": psutil.virtual_memory().total, "python": sys.version, "psutil": psutil.__version__,
        "server": build, "binary_sha256": sha256(server), "models": manifest,
        "scripts": {p.name: sha256(p) for p in ROOT.glob("*.py")},
        "flags": FLAGS, "generation": generation, "order": ORDER, "warmup": WARMUP,
        "chat_template": chat("{prompt}"), "rss_interval_s": SAMPLE_SECONDS,
        "datasets": sources, "tasks_sha256": digest(snapshot), "task_count": len(rows),
    }
    if project:
        config["prompt_version"] = args.prompt_version or "v2"
    if args.subset:
        config["subset"] = [row["id"] for row in rows]
    (out / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print(out, flush=True)
    fingerprints = {}
    with (out / "results.jsonl").open("x", encoding="utf-8", newline="\n") as results:
        for repeat, order in enumerate(ORDER, 1):
            for fmt in order:
                log = out / f"{repeat}-{fmt}.log"
                with serve(server, args.models / f"{fmt}.gguf", log) as client:
                    for row in [WARMUP, *rows]:
                        record = run_task(client, row, fingerprints, generation)
                        record.update(format=fmt, repeat=repeat, warmup=row is WARMUP,
                                      model_bytes=manifest["files"][fmt]["bytes"])
                        results.write(dump(record) + "\n")
                        results.flush()
                        print(repeat, fmt, row["id"], record["input_tokens"],
                              record["output_tokens"], record["stop_type"], flush=True)
    (out / "complete").write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")


if __name__ == "__main__":
    main()
