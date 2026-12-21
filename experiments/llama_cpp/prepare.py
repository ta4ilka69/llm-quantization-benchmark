"""Build both quants directly from a single verified BF16 GGUF."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local"
MODELS = LOCAL / "models"
UPSTREAM = LOCAL / "upstream"
REVISION = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
LLAMA_COMMIT = "832aa947623fff3cf91c1169d5684afba5768d26"
FORMATS = ("BF16", "Q8_0", "Q4_0")
SOURCE = {
    "config.json": "1ddb5b89ebc90dcb417a45c213d818577e65976454d29385c8f6140771d95197",
    "generation_config.json": "2325da0f15bb848e018c5ae071b7943332e9f871d6b60e2ed22ca97d4cb993d2",
    "tokenizer.json": "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
    "tokenizer_config.json": "d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910",
    "merges.txt": "8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5",
    "model.safetensors.index.json": "0d660e94b165eb912669a5249dff44b83188c4777a07ddb9611fb78d91b0578d",
    "model-00001-of-00002.safetensors": "169ad53ec313c3a34b06c0809216e4fc072cce444a5d4ff2b59690d064130ed5",
    "model-00002-of-00002.safetensors": "912becff8d60672aa8628ef08c05898d9adf17c2ad4ae3caf99b065622fdeff9",
}


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def describe(models):
    return {fmt: {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for fmt in FORMATS for path in [models / f"{fmt}.gguf"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quantize", type=Path, default=LOCAL / "build/bin/llama-quantize")
    args = parser.parse_args()
    commit = subprocess.check_output(["git", "-C", UPSTREAM, "rev-parse", "HEAD"], text=True).strip()
    if commit != LLAMA_COMMIT:
        raise ValueError(f"Expected llama.cpp {LLAMA_COMMIT}, found {commit}")

    source = LOCAL / "source"
    source.mkdir(parents=True, exist_ok=True)
    for name, digest in SOURCE.items():
        path = source / name
        if not path.exists():
            subprocess.run(["curl", "--fail", "--location", "--proto", "=https", "--retry", "3",
                            f"https://huggingface.co/Qwen/Qwen3-1.7B/resolve/{REVISION}/{name}",
                            "-o", path.with_suffix(".part")], check=True)
            path.with_suffix(".part").replace(path)
        if sha256(path) != digest:
            raise ValueError(f"SHA-256 mismatch: {path}")
    if {p.name for p in source.iterdir()} != SOURCE.keys():
        raise ValueError("Unexpected files in .local/source")

    MODELS.mkdir(parents=True, exist_ok=False)
    base = MODELS / "BF16.gguf"
    subprocess.run([sys.executable, UPSTREAM / "convert_hf_to_gguf.py", source,
                    "--outfile", base, "--outtype", "bf16"],
                   env={**os.environ, "HF_HUB_OFFLINE": "1"}, check=True)
    for fmt in FORMATS[1:]:
        subprocess.run([args.quantize, base, MODELS / f"{fmt}.gguf", fmt], check=True)
    manifest = {"model": "Qwen/Qwen3-1.7B", "revision": REVISION, "llama_commit": commit,
                "source_sha256": SOURCE, "files": describe(MODELS)}
    (MODELS / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
