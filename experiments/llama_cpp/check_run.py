"""Check completeness and summarize each task separately, excluding warmups."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import median

from prepare import sha256


def check(directory):
    if not (directory / "complete").is_file():
        raise ValueError("Missing completion marker")
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    data = directory / "tasks.jsonl"
    if sha256(data) != config["tasks_sha256"]:
        raise ValueError("Task snapshot checksum mismatch")
    tasks = [json.loads(line) for line in data.read_text(encoding="utf-8").splitlines()]
    if len(tasks) != config["task_count"]:
        raise ValueError("Task count mismatch")
    hashes = {}
    groups = defaultdict(list)
    with (directory / "results.jsonl").open(encoding="utf-8") as file:
        for repeat, order in enumerate(config["order"], 1):
            for fmt in order:
                for task in [config["warmup"], *tasks]:
                    row = json.loads(file.readline())
                    key = (repeat, fmt, task["id"])
                    timing = row["timings"]
                    if (row["repeat"], row["format"], row["id"]) != key:
                        raise ValueError(f"Unexpected result, expected {key}")
                    if (hashes.setdefault(task["id"], row["input_sha256"]) != row["input_sha256"]
                            or row["input_tokens"] != timing["prompt_n"] or timing["cache_n"]
                            or row["output_tokens"] != timing["predicted_n"]
                            or len(row["output_ids"]) != row["output_tokens"]
                            or row["model_bytes"] != config["models"]["files"][fmt]["bytes"]
                            or row["peak_rss_bytes"] <= 0 or row["wall_ms"] <= 0
                            or row["warmup"] != (task == config["warmup"])):
                        raise ValueError(f"Inconsistent measurements for {key}")
                    if not row["warmup"]:
                        groups[fmt, task["id"]].append(row)
        if file.read().strip():
            raise ValueError("Unexpected extra results")
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    groups = check(parser.parse_args().directory)
    print("format id repeats input output prompt_ms predicted_ms wall_ms peak_RSS_MiB limits")
    for (fmt, task), rows in groups.items():
        print(fmt, task, len(rows), rows[0]["input_tokens"], median(r["output_tokens"] for r in rows),
              median(r["timings"]["prompt_ms"] for r in rows),
              median(r["timings"]["predicted_ms"] for r in rows),
              round(median(r["wall_ms"] for r in rows), 2),
              round(median(r["peak_rss_bytes"] for r in rows) / 2**20, 1),
              sum(r["stop_type"] == "limit" for r in rows))


if __name__ == "__main__":
    main()
