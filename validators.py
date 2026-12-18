"""Модуль валидации входных данных форм и API."""
from datetime import datetime
import re

from errors import ValidationError

PHONE_RE = re.compile(r"^\+?[0-9]{10,15}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
NAME_RE = re.compile(r"^[А-Яа-яЁёA-Za-z\s\-]{2,100}$")

STATUS_TITLES = {
    "new": "Новая",
    "in_work": "В работе",
    "approved": "Одобрена",
    "rejected": "Отклонена",
}


def _clean(value):
    """Убирает пробелы по краям и неразрывные пробелы."""
    if value is None:
        return ""
    return str(value).replace("\u00a0", " ").strip()


def validate_client_name(raw):
    """Проверяет ФИО клиента."""
    value = _clean(raw)
    if not value:
        raise ValidationError("Укажите фамилию и имя", payload={"field": "client_name"})
    if len(value) < 2:
        raise ValidationError("Слишком короткое имя", payload={"field": "client_name"})
    if len(value) > 100:
        raise ValidationError("Имя длиннее 100 символов", payload={"field": "client_name"})
    if not NAME_RE.match(value):
        raise ValidationError(
            "Имя может содержать только буквы, пробел и дефис",
            payload={"field": "client_name"},
        )
    return value


def validate_phone(raw):
    """Проверяет номер телефона."""
    value = _clean(raw).replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if not value:
        raise ValidationError("Укажите телефон", payload={"field": "phone"})
    if not PHONE_RE.match(value):
        raise ValidationError(
            "Телефон должен содержать от 10 до 15 цифр",
            payload={"field": "phone"},
        )
    return value


def validate_email(raw):
    """Проверяет адрес электронной почты."""
    value = _clean(raw)
    if not value:
        raise ValidationError("Укажите e-mail", payload={"field": "email"})
    if len(value) > 120:
        raise ValidationError("E-mail длиннее 120 символов", payload={"field": "email"})
    if not EMAIL_RE.match(value):
        raise ValidationError("Некорректный e-mail", payload={"field": "email"})
    return value


def validate_amount(raw, product=None):
    """Проверяет сумму заявки."""
    value = _clean(raw).replace(" ", "")
    if not value:
        raise ValidationError("Укажите сумму", payload={"field": "amount"})
    try:
        amount = int(float(value))
    except (TypeError, ValueError):
        raise ValidationError(
            "Сумма должна быть целым числом", payload={"field": "amount"}
        )
    if amount <= 0:
        raise ValidationError("Сумма должна быть больше нуля", payload={"field": "amount"})
    if amount > 100_000_000:
        raise ValidationError("Сумма превышает допустимый лимит", payload={"field": "amount"})
    if product is not None and amount < product["min_amount"]:
        raise ValidationError(
            "Минимальная сумма по продукту — %d ₽" % product["min_amount"],
            payload={"field": "amount"},
        )
    return amount


def validate_term(raw, product=None):
    """Проверяет срок заявки в месяцах."""
    value = _clean(raw)
    if not value:
        raise ValidationError("Укажите срок", payload={"field": "term"})
    try:
        term = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Срок должен быть числом", payload={"field": "term"})
    if term < 1 or term > 360:
        raise ValidationError(
            "Срок должен быть от 1 до 360 месяцев", payload={"field": "term"}
        )
    if product is not None and term > product["terms"]:
        raise ValidationError(
            "Максимальный срок по продукту — %d мес." % product["terms"],
            payload={"field": "term"},
        )
    return term


def validate_comment(raw):
    """Проверяет комментарий клиента."""
    value = _clean(raw)
    if len(value) > 500:
        raise ValidationError(
            "Комментарий длиннее 500 символов", payload={"field": "comment"}
        )
    return value


def validate_application(payload, product):
    """Валидирует весь набор полей заявки."""
    return {
        "client_name": validate_client_name(payload.get("client_name")),
        "phone": validate_phone(payload.get("phone")),
        "email": validate_email(payload.get("email")),
        "amount": validate_amount(payload.get("amount"), product),
        "term": validate_term(payload.get("term"), product),
        "comment": validate_comment(payload.get("comment")),
    }


def validate_status(raw):
    """Проверяет допустимость статуса заявки."""
    value = _clean(raw)
    if value not in STATUS_TITLES:
        raise ValidationError("Недопустимый статус заявки", payload={"field": "status"})
    return value


def validate_login(raw):
    """Проверяет логин менеджера."""
    value = _clean(raw)
    if not re.match(r"^[A-Za-z0-9_.\-]{3,50}$", value):
        raise ValidationError("Некорректный логин", payload={"field": "login"})
    return value


def validate_password(raw):
    """Проверяет пароль менеджера."""
    value = "" if raw is None else str(raw)
    if len(value) < 6:
        raise ValidationError("Пароль короче 6 символов", payload={"field": "password"})
    if len(value) > 128:
        raise ValidationError("Пароль длиннее 128 символов", payload={"field": "password"})
    return value


def validate_date(raw, field="date"):
    """Проверяет дату в формате ГГГГ-ММ-ДД; пустое значение допустимо."""
    value = _clean(raw)
    if not value:
        return ""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValidationError("Дата должна быть в формате ГГГГ-ММ-ДД", payload={"field": field})
    return value
