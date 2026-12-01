import re


def extract_core(answer: str) -> str:
    """Отрезает пояснения: сначала скобки, потом всё после первой точки"""
    answer = re.sub(r"\([^)]*\)", " ", answer)
    answer = answer.split(".")[0]
    return " ".join(answer.split())


def normalize(text: str) -> str:
    """Приводит к сравнению: регистр, ё, пунктуация, пробелы"""
    text = text.lower().replace("ё", "е")
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def is_correct(user_text: str, reference: str) -> bool:
    """Проверяет, совпадает ли ответ пользователя с эталоном"""
    user = normalize(user_text)
    correct = normalize(extract_core(reference))
    return bool(user) and (user == correct or correct.startswith(user))
