"""Сборка приложения: регистрация модулей и маршрутов."""
import logging
from logging.handlers import RotatingFileHandler
import os

from flask import Flask

import auth
import db
import errors
import routes_api
import routes_web
import services


def create_app(config_object=None):
    """Создаёт и настраивает экземпляр приложения."""
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_object or "config.Config")

    _configure_logging(app)

    db.init_app(app)
    errors.register_error_handlers(app)
    app.register_blueprint(routes_web.bp)
    app.register_blueprint(routes_api.bp)

    app.jinja_env.globals.update(
        current_manager=auth.current_manager,
        status_titles=services.__dict__.get("STATUS_TITLES", {}),
    )
    app.jinja_env.filters["money"] = _format_money

    with app.app_context():
        services.seed_products()
        services.seed_manager()

    return app


def _format_money(value):
    """Форматирует число как денежную сумму."""
    try:
        return "{:,.0f}".format(float(value)).replace(",", " ")
    except (TypeError, ValueError):
        return value


def _configure_logging(app):
    """Настраивает журналирование в файл и консоль."""
    level = getattr(logging, app.config.get("LOG_LEVEL", "INFO"))
    logger = logging.getLogger("vtb")
    logger.setLevel(level)
    if logger.handlers:
        return
    if app.config.get("TESTING"):
        return

    log_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
    os.makedirs(log_dir, exist_ok=True)
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, "app.log"), maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logger.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(console)
