"""Бизнес-логика: продукты, заявки, менеджеры, аудит."""
from werkzeug.security import check_password_hash, generate_password_hash

import db
from errors import ConflictError, NotFoundError, ValidationError
from validators import STATUS_TITLES, validate_application

PRODUCT_SEED = [
    (
        "Кредитная карта «Мультикарта»",
        "credit_card",
        24.9,
        "Карта с беспроцентным периодом до 110 дней и кэшбэком до 3 % "
        "в выбранных категориях покупок.",
        30_000,
        60,
    ),
    (
        "Ипотека «Строим вместе»",
        "mortgage",
        8.9,
        "Жилищный кредит на новостройку или вторичное жильё с возможностью "
        "досрочного погашения без комиссии.",
        500_000,
        360,
    ),
    (
        "Вклад «Доходный»",
        "deposit",
        16.5,
        "Срочный вклад с фиксированной ставкой и выплатой процентов "
        "в конце срока.",
        50_000,
        24,
    ),
    (
        "Потребительский кредит «Реальный»",
        "cash_loan",
        19.9,
        "Наличные на любые цели без залога и поручителей, "
        "решение за один визит.",
        100_000,
        84,
    ),
]

CATEGORY_TITLES = {
    "credit_card": "Кредитные карты",
    "mortgage": "Ипотека",
    "deposit": "Вклады",
    "cash_loan": "Потребительские кредиты",
}


def seed_products():
    """Заполняет справочник продуктов, если он пуст."""
    count = db.query("SELECT COUNT(*) AS c FROM product", one=True)["c"]
    if count:
        return
    for title, category, rate, description, min_amount, terms in PRODUCT_SEED:
        db.execute(
            "INSERT INTO product (title, category, rate, description, min_amount, terms) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (title, category, rate, description, min_amount, terms),
        )


def seed_manager(login="manager", password="manager123", full_name="Мышелова Ольга Юрьевна"):
    """Создаёт учётную запись менеджера по умолчанию."""
    existing = db.query("SELECT id FROM manager WHERE login = ?", (login,), one=True)
    if existing:
        return existing["id"]
    return db.execute(
        "INSERT INTO manager (login, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
        (login, generate_password_hash(password), full_name, "manager"),
    )


def list_products(only_active=True):
    """Возвращает список банковских продуктов."""
    sql = "SELECT * FROM product"
    if only_active:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id"
    return db.query(sql)


def get_product(product_id):
    """Возвращает продукт по идентификатору или возбуждает NotFoundError."""
    try:
        product_id = int(product_id)
    except (TypeError, ValueError):
        raise NotFoundError("Продукт не найден")
    product = db.query("SELECT * FROM product WHERE id = ?", (product_id,), one=True)
    if product is None:
        raise NotFoundError("Продукт не найден")
    return product


def create_application(product_id, payload):
    """Валидирует и сохраняет заявку клиента."""
    product = get_product(product_id)
    if not product["is_active"]:
        raise ConflictError("Продукт снят с продажи")
    data = validate_application(payload, product)
    return db.execute(
        "INSERT INTO application "
        "(product_id, client_name, phone, email, amount, term, comment, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, 'new')",
        (
            product["id"],
            data["client_name"],
            data["phone"],
            data["email"],
            data["amount"],
            data["term"],
            data["comment"],
        ),
    )


def list_applications(status=None, product_id=None, query=None, date_from=None, date_to=None):
    """Возвращает заявки с фильтрацией по статусу, продукту, поиску и датам."""
    sql = (
        "SELECT a.*, p.title AS product_title, m.full_name AS manager_name "
        "FROM application a "
        "JOIN product p ON p.id = a.product_id "
        "LEFT JOIN manager m ON m.id = a.manager_id WHERE 1 = 1"
    )
    params = []
    if status:
        sql += " AND a.status = ?"
        params.append(status)
    if product_id:
        sql += " AND a.product_id = ?"
        params.append(product_id)
    if query:
        pattern = "%" + query + "%"
        sql += (
            " AND (a.client_name LIKE ? OR a.phone LIKE ? "
            "OR a.email LIKE ? OR a.comment LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern])
    if date_from:
        sql += " AND a.created_at >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND a.created_at <= ?"
        params.append(date_to + " 23:59:59")
    sql += " ORDER BY a.created_at DESC, a.id DESC"
    return db.query(sql, tuple(params))


def get_application(application_id):
    """Возвращает заявку по идентификатору."""
    try:
        application_id = int(application_id)
    except (TypeError, ValueError):
        raise NotFoundError("Заявка не найдена")
    row = db.query(
        "SELECT a.*, p.title AS product_title, m.full_name AS manager_name "
        "FROM application a "
        "JOIN product p ON p.id = a.product_id "
        "LEFT JOIN manager m ON m.id = a.manager_id "
        "WHERE a.id = ?",
        (application_id,),
        one=True,
    )
    if row is None:
        raise NotFoundError("Заявка не найдена")
    return row


ALLOWED_TRANSITIONS = {
    "new": {"in_work", "rejected"},
    "in_work": {"approved", "rejected"},
    "approved": set(),
    "rejected": {"in_work"},
}


def change_status(application_id, new_status, manager_id):
    """Меняет статус заявки с проверкой допустимости перехода."""
    if new_status not in STATUS_TITLES:
        raise ValidationError("Недопустимый статус заявки")
    application = get_application(application_id)
    current = application["status"]
    if new_status == current:
        raise ConflictError("Заявка уже находится в этом статусе")
    if new_status not in ALLOWED_TRANSITIONS[current]:
        raise ConflictError(
            "Переход из статуса «%s» в «%s» недопустим"
            % (STATUS_TITLES[current], STATUS_TITLES[new_status])
        )
    db.execute(
        "UPDATE application SET status = ?, manager_id = ?, updated_at = datetime('now') "
        "WHERE id = ?",
        (new_status, manager_id, application["id"]),
    )
    db.execute(
        "INSERT INTO audit_log (application_id, manager_id, action) VALUES (?, ?, ?)",
        (application["id"], manager_id, "status:%s->%s" % (current, new_status)),
    )
    return get_application(application["id"])


def application_stats():
    """Возвращает сводку по количеству заявок в каждом статусе."""
    rows = db.query("SELECT status, COUNT(*) AS c FROM application GROUP BY status")
    stats = {key: 0 for key in STATUS_TITLES}
    for row in rows:
        stats[row["status"]] = row["c"]
    stats["total"] = sum(stats[key] for key in STATUS_TITLES)
    return stats


def authenticate(login, password):
    """Проверяет логин и пароль менеджера."""
    manager = db.query("SELECT * FROM manager WHERE login = ?", (login,), one=True)
    if manager is None or not manager["is_active"]:
        raise ValidationError("Неверный логин или пароль")
    if not check_password_hash(manager["password_hash"], password):
        raise ValidationError("Неверный логин или пароль")
    return manager


def get_manager(manager_id):
    """Возвращает менеджера по идентификатору."""
    manager = db.query("SELECT * FROM manager WHERE id = ?", (manager_id,), one=True)
    if manager is None:
        raise NotFoundError("Пользователь не найден")
    return manager
