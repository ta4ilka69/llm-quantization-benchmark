import os
from pathlib import Path

# Download the model into this project rather than a global user cache.
PROJECT_DIR = Path(__file__).resolve().parent
os.environ["HF_HOME"] = str(PROJECT_DIR / "hf_cache")

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


MODEL_ID = "Qwen/Qwen3-1.7B"
MAX_INPUT_TOKENS = 1024
MAX_NEW_TOKENS = 128


def main():
    if not torch.cuda.is_available():
        raise SystemExit(
            "CUDA недоступна. Сначала проверь установку PyTorch и драйвер NVIDIA."
        )

    print("Видеокарта:", torch.cuda.get_device_name(0))
    print("PyTorch:", torch.__version__)
    print("CUDA в PyTorch:", torch.version.cuda)
    print("Модель:", MODEL_ID)
    print("Режим: 16 бит (float16), вся модель на видеокарте")
    print("Папка скачивания:", os.environ["HF_HOME"])
    print("Загрузка токенизатора и весов. В первый раз нужен интернет...")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.float16,
        device_map={"": 0},
        attn_implementation="sdpa",
        use_safetensors=True,
    )
    model.eval()

    # Fix greedy generation for this initial smoke test.
    model.generation_config.do_sample = False
    model.generation_config.temperature = None
    model.generation_config.top_p = None
    model.generation_config.top_k = None
    model.generation_config.min_p = None

    print("Модель загружена.")
    print("Ревизия модели:", getattr(model.config, "_commit_hash", "не определена"))
    print("Каждый запрос обрабатывается отдельно, без истории переписки.")

    def ask(prompt):
        messages = [{"role": "user", "content": prompt}]
        formatted_prompt = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        inputs = tokenizer(formatted_prompt, return_tensors="pt")
        input_length = inputs["input_ids"].shape[1]
        if input_length > MAX_INPUT_TOKENS:
            return (
                f"Слишком длинный запрос: {input_length} токенов. "
                f"Лимит для первого запуска: {MAX_INPUT_TOKENS}. Сократи текст."
            )
        inputs = inputs.to("cuda:0")
        with torch.inference_mode():
            output = model.generate(
                **inputs,
                max_new_tokens=MAX_NEW_TOKENS,
                use_cache=True,
                pad_token_id=tokenizer.eos_token_id,
            )
        answer_tokens = output[0, input_length:]
        answer = tokenizer.decode(answer_tokens, skip_special_tokens=True).strip()
        if len(answer_tokens) >= MAX_NEW_TOKENS:
            answer += "\n[Достигнут лимит длины ответа; ответ мог оборваться.]"
        return answer

    examples = [
        (
            "Проверка классификации",
            "Определи категорию обращения: оплата, доставка или возврат. "
            "Ответь только названием одной категории.\n"
            "Обращение: Заказ должен был приехать вчера, но курьер не приехал.",
        ),
        (
            "Проверка извлечения чисел",
            "Извлеки из текста сумму заказа в рублях и количество товаров. "
            'Верни только JSON с ключами "amount_rub" и "item_count". '
            "Значения должны быть числами.\n"
            "Текст: В заказе 3 товара, общая стоимость — 1250 рублей.",
        ),
    ]
    for title, prompt in examples:
        print("\n" + title)
        print("Запрос:", prompt)
        print("Ответ:", ask(prompt))

    print("\nТеперь можно вводить свои вопросы одной строкой.")
    print("Для завершения введи exit или выход.")
    while True:
        try:
            prompt = input("\nТы: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if prompt.lower() in {"exit", "quit", "выход"}:
            break
        if prompt:
            print("Модель:", ask(prompt))


if __name__ == "__main__":
    main()
