"""REST API для интеграции с внешними системами."""
from flask import Blueprint, jsonify, request, session

import services
from errors import AuthError
from validators import STATUS_TITLES, validate_date, validate_status

bp = Blueprint("api", __name__, url_prefix="/api")


def _require_api_auth():
    """Проверяет авторизацию для API-запросов."""
    if session.get("manager_id") is None:
        raise AuthError("Требуется авторизация")


@bp.route("/products")
def products():
    """Возвращает список активных продуктов."""
    rows = services.list_products()
    return jsonify(
        {
            "items": [dict(row) for row in rows],
            "count": len(rows),
            "categories": services.CATEGORY_TITLES,
        }
    )


@bp.route("/products/<int:product_id>")
def product_detail(product_id):
    """Возвращает один продукт."""
    return jsonify(dict(services.get_product(product_id)))


@bp.route("/applications", methods=["POST"])
def create_application():
    """Создаёт заявку через API."""
    payload = request.get_json(silent=True) or {}
    product_id = payload.get("product_id") or request.args.get("product_id")
    application_id = services.create_application(product_id, payload)
    application = services.get_application(application_id)
    return jsonify({"id": application["id"], "status": application["status"]}), 201


@bp.route("/applications")
def applications():
    """Возвращает список заявок с фильтрами (только для авторизованных)."""
    _require_api_auth()
    status = request.args.get("status") or None
    if status:
        status = validate_status(status)
    product_id = request.args.get("product") or None
    if product_id:
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            product_id = None
    query = (request.args.get("q") or "").strip() or None
    date_from = validate_date(request.args.get("date_from"), "date_from") or None
    date_to = validate_date(request.args.get("date_to"), "date_to") or None
    rows = services.list_applications(
        status=status,
        product_id=product_id,
        query=query,
        date_from=date_from,
        date_to=date_to,
    )
    return jsonify(
        {
            "items": [dict(row) for row in rows],
            "count": len(rows),
            "stats": services.application_stats(),
        }
    )


@bp.route("/applications/<int:application_id>")
def application_detail(application_id):
    """Возвращает одну заявку (только для авторизованных)."""
    _require_api_auth()
    return jsonify(dict(services.get_application(application_id)))


@bp.route("/applications/<int:application_id>/status", methods=["PATCH", "POST"])
def update_status(application_id):
    """Изменяет статус заявки через API."""
    _require_api_auth()
    payload = request.get_json(silent=True) or {}
    status = validate_status(payload.get("status"))
    manager_id = session.get("manager_id")
    updated = services.change_status(application_id, status, manager_id)
    return jsonify(dict(updated))


@bp.route("/stats")
def stats():
    """Возвращает сводную статистику по заявкам."""
    _require_api_auth()
    return jsonify(
        {
            "stats": services.application_stats(),
            "status_titles": STATUS_TITLES,
        }
    )


@bp.route("/health")
def health():
    """Проверка работоспособности сервиса."""
    return jsonify({"status": "ok", "version": "1.0.0"})
