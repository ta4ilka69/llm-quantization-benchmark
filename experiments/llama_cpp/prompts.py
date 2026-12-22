"""Versioned instructions. Only task statements and public field names go into prompts."""
import json

# These seven questions require only numeric results. Use neutral labels, including
# for changes whose direction the model has to determine.
NUMERIC_FIELDS = {
    "math-53": ["точка заказа", "день заказа", "до поступления", "после поступления"],
    "math-58": ["платёж", "проценты", "остаток", "досрочные проценты", "экономия"],
    "math-66": ["исходный бюджет", "новый бюджет", "изменение", "изменение в процентах", "резерв"],
    "math-68": ["BF16 MiB", "BF16 токены", "8 бит MiB", "8 бит токены", "4 бита MiB", "4 бита токены"],
    "math-70": ["пригодны", "брак", "затраты", "на деталь"],
    "math-74": ["ожидаемая прибыль", "P(2200)", "P(1500)", "P(1000)", "P(300)", "P(<1500)"],
    "math-75": ["по стоимости", "по времени", "разница стоимости", "разница времени"],
}
MATH = (
    'Приведи решение и все запрошенные обоснования. В конце с новой строки напиши ИТОГ '
    'и затем один JSON-объект без Markdown. Ключи — названия искомых величин или переменные, '
    'значения — строки с результатами. Сохрани знаки и проценты.'
)
EXTRACTION = (
    'Верни только JSON без Markdown. Для каждого запрошенного поля используй короткое название '
    'и запись {"название поля":{"значение":"ответ","цитата":"дословный фрагмент"}}. '
    'Для нескольких цитат допустим массив строк. Если сведений нет, поставь null в обоих значениях. Сохрани ведущие нули.'
)


def instruction(row):
    if row["type"] == "extraction":
        return EXTRACTION
    if row["type"] != "math":
        return ""
    fields = NUMERIC_FIELDS.get(row["id"])
    if not fields:
        return MATH
    extra = {
        "math-66": " Изменение считай как новый бюджет минус исходный.",
        "math-75": " Для стоимости вычти сжатую из исходной, для времени — исходное из сжатого (секунды).",
    }.get(row["id"], "")
    return ("Верни только один JSON-объект без Markdown. Значения — строки с числами без единиц, "
            "для процентов сохрани знак %. Используй точно эти ключи "
            + json.dumps(fields, ensure_ascii=False) + "." + extra)


def format_prompts(rows, version):
    if version == "v1":
        return rows
    if version != "v2":
        raise ValueError(f"Unknown prompt version: {version}")
    return [dict(row, prompt=row["prompt"] + "\n\n" + suffix) if (suffix := instruction(row))
            else row for row in rows]
