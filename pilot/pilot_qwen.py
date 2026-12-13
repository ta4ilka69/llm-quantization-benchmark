"""One source text, two tasks, three precisions. This is a pilot, not a study."""

import argparse
import gc
import importlib.metadata
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

# One cache for the whole project: run_qwen.py at the root downloads into the same folder.
ROOT = Path(__file__).resolve().parent
PROJECT_DIR = ROOT.parent
os.environ["HF_HOME"] = str(PROJECT_DIR / "hf_cache")
DEFAULT_MODEL = "Qwen/Qwen3-1.7B"
DEFAULT_REVISION = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
REPEATS = 3
MAX_NEW_TOKENS = 128
DEFAULT_OUTPUT = ROOT / "pilot_results"
TEXT = (
    "Заказ №70431 оформлен 12.10.2026. В заказе было 2 товара по 740,25 рубля, "
    "общая стоимость товаров — 1480,50 рубля. Доставка оплачена отдельно: "
    "199 рублей. Заказ уже получил, но товары не подошли. "
    "Хочу вернуть оба товара и получить деньги за них обратно."
)
TASKS = [
    {
        "name": "classification",
        "instruction": (
            "Определи основную цель обращения. Выбери одну категорию: "
            "оплата, доставка, возврат. Верни только JSON без пояснений "
            'и без Markdown: {"category": "название категории"}.'
        ),
        "expected": {"category": "возврат"},
    },
    {
        "name": "extraction",
        "instruction": (
            "Извлеки общую стоимость товаров без доставки (amount_rub), "
            "число товаров в исходном заказе (item_count) и стоимость "
            "доставки (delivery_rub). Верни только JSON с этими тремя ключами, "
            "без пояснений и без Markdown. Все значения — JSON-числа; "
            "для дробной части используй точку."
        ),
        "expected": {"amount_rub": 1480.5, "item_count": 2, "delivery_rub": 199},
    },
]


def evaluate(answer, expected):
    try:
        parsed = json.loads(answer)
    except (json.JSONDecodeError, TypeError):
        return {"correct": False, "format_ok": False, "fields": {}}
    format_ok = isinstance(parsed, dict) and set(parsed) == set(expected)
    fields = {}
    for key, target in expected.items():
        value = parsed.get(key) if isinstance(parsed, dict) else None
        if isinstance(target, str):
            fields[key] = isinstance(value, str) and value.strip().casefold() == target
        else:
            fields[key] = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and value == target
            )
            format_ok = format_ok and isinstance(value, (int, float)) and not isinstance(value, bool)
    return {"correct": bool(format_ok and all(fields.values())),
            "format_ok": bool(format_ok), "fields": fields}


def worker(bits, model_id, revision, results_dir):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise SystemExit("CUDA недоступна: проверь драйвер и установку PyTorch.")
    results_dir.mkdir(parents=True, exist_ok=True)
    print(f"\nЗагрузка {bits}-битной конфигурации...", flush=True)
    torch.manual_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
    kwargs = dict(
        revision=revision,
        torch_dtype=torch.float16,
        device_map={"": 0},
        attn_implementation="sdpa",
        use_safetensors=True,
    )
    if bits == 8:
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_8bit=True, llm_int8_threshold=6.0,
            llm_int8_enable_fp32_cpu_offload=False,
        )
    elif bits == 4:
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=False,
        )
    model = AutoModelForCausalLM.from_pretrained(model_id, **kwargs)
    model.eval()
    model.generation_config.do_sample = False
    for key in ("temperature", "top_p", "top_k", "min_p"):
        setattr(model.generation_config, key, None)
    if any(p.device.type != "cuda" for p in model.parameters()):
        raise RuntimeError("Часть модели оказалась вне GPU; сравнение остановлено.")

    # A branch such as "main" moves between runs; the commit it resolved to does not.
    commit = getattr(model.config, "_commit_hash", None)
    report = {
        "model": model_id, "revision": commit or revision,
        "revision_requested": revision, "bits": bits,
        "device": torch.cuda.get_device_name(0), "cuda": torch.version.cuda,
        "versions": {name: importlib.metadata.version(name) for name in
                     ("torch", "transformers", "accelerate", "bitsandbytes")},
        "quantization": model.config.quantization_config.to_dict() if bits != 16 else None,
        "protocol": {"repeats": REPEATS, "warmups_per_task": 1,
                     "max_new_tokens": MAX_NEW_TOKENS, "do_sample": False,
                     "enable_thinking": False, "attention": "sdpa",
                     "memory_metric": "torch.cuda.max_memory_allocated (total live tensors, bytes)",
                     "note": "One source text only. No statistical hypothesis test."},
        "source_text": TEXT, "tasks": [],
    }
    for task in TASKS:
        prompt = task["instruction"] + "\nОбращение:\n" + TEXT
        text = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}], tokenize=False,
            add_generation_prompt=True, enable_thinking=False,
        )
        inputs = tokenizer(text, return_tensors="pt").to("cuda:0")
        input_length = inputs["input_ids"].shape[1]
        if input_length > 1024:
            raise RuntimeError("Текст превышает лимит пилота: 1024 токена.")

        def generate():
            with torch.inference_mode():
                return model.generate(
                    **inputs, max_new_tokens=MAX_NEW_TOKENS,
                    use_cache=True, pad_token_id=tokenizer.eos_token_id,
                )

        warmup = generate()
        torch.cuda.synchronize()
        del warmup
        gc.collect()
        runs = []
        for repeat in range(REPEATS):
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            start = time.perf_counter()
            output = generate()
            torch.cuda.synchronize()
            elapsed = time.perf_counter() - start
            peak = torch.cuda.max_memory_allocated()
            reserved = torch.cuda.max_memory_reserved()
            ids = output[0, input_length:]
            answer = tokenizer.decode(ids, skip_special_tokens=True).strip()
            score = evaluate(answer, task["expected"])
            run = {"repeat": repeat + 1, "answer": answer,
                   "seconds": elapsed, "peak_allocated_bytes": peak,
                   "peak_reserved_bytes": reserved,
                   "output_tokens": len(ids),
                   "hit_token_limit": len(ids) >= MAX_NEW_TOKENS, **score}
            runs.append(run)
            del ids, output
        report["tasks"].append({"name": task["name"], "prompt": prompt,
                                "expected": task["expected"],
                                "input_tokens": input_length, "runs": runs})
        first = runs[0]
        print(f"\nЗадача: {task['name']}")
        print("Эталон:", json.dumps(task["expected"], ensure_ascii=False))
        print("Ответ: ", first["answer"])
        print("Верно во всех повторах:", all(r["correct"] for r in runs))
        print("Поля:", first["fields"])
        print("Пик памяти тензоров, MiB:", round(max(r["peak_allocated_bytes"] for r in runs) / 2**20, 1))
        print("Медиана времени, с:", round(statistics.median(r["seconds"] for r in runs), 3), flush=True)
        del inputs
    path = results_dir / f"pilot_{bits}bit.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nМодель: {model_id}, ревизия: {report['revision']}")
    print("Результаты:", path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bits", type=int, choices=[16, 8, 4])
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help="модель на Hugging Face (по умолчанию %(default)s)")
    parser.add_argument("--revision", help="тег, ветка или commit; по умолчанию commit "
                        "из скрипта для базовой модели и main для остальных")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="папка для pilot_<bits>bit.json и summary.json "
                             "(по умолчанию pilot/pilot_results)")
    args = parser.parse_args()
    # The pinned commit belongs to the default model only.
    revision = args.revision or (DEFAULT_REVISION if args.model == DEFAULT_MODEL else "main")
    if args.bits is not None:
        worker(args.bits, args.model, revision, args.output)
        return
    print("Один текст, две задачи. Каждый вариант — в отдельном процессе.", flush=True)
    for bits in [16, 8, 4]:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--bits", str(bits),
                        "--model", args.model, "--revision", revision,
                        "--output", str(args.output)], check=True)
    reports = {bits: json.loads((args.output / f"pilot_{bits}bit.json").read_text(encoding="utf-8"))
               for bits in [16, 8, 4]}
    if len({(report["model"], report["revision"]) for report in reports.values()}) != 1:
        raise SystemExit("В папке отчёты разных моделей или ревизий: сравнение остановлено.")
    print("\nИТОГ ПИЛОТА")
    summary = []
    for index, task in enumerate(TASKS):
        baseline = max(r["peak_allocated_bytes"] for r in reports[16]["tasks"][index]["runs"])
        for bits in [16, 8, 4]:
            runs = reports[bits]["tasks"][index]["runs"]
            peak = max(r["peak_allocated_bytes"] for r in runs)
            row = {"task": task["name"], "bits": bits,
                   "correct_in_all_repeats": all(r["correct"] for r in runs),
                   "peak_allocated_mib": round(peak / 2**20, 1),
                   "median_seconds": round(statistics.median(r["seconds"] for r in runs), 3),
                   "tensor_memory_saving_pct": round(100 * (1 - peak / baseline), 1)}
            summary.append(row)
            print(json.dumps(row, ensure_ascii=False))
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nРезультаты:", args.output)
    print("Повторы измеряют ресурсы. Это всё ещё один текст, а не три независимых примера.")
    print("Память — тензоры PyTorch; память драйвера и некоторые внешние выделения не учтены.")
    print("H1 и H2 по этому пилоту не подтверждаются и не опровергаются.")


if __name__ == "__main__":
    main()
