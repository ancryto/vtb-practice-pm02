"""Тесты приложения. Запуск: python -m pytest tests -v"""
import os
import sys

import pytest

SITE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SITE_DIR not in sys.path:
    sys.path.insert(0, SITE_DIR)

from app import create_app  # noqa: E402
from config import TestConfig, TEST_DB  # noqa: E402
import db as db_module  # noqa: E402


def _reset_database():
    """Удаляет файл тестовой БД перед созданием приложения."""
    if os.path.exists(TEST_DB):
        try:
            os.remove(TEST_DB)
        except OSError:
            pass


@pytest.fixture()
def app():
    """Создаёт приложение с тестовой конфигурацией и чистой БД."""
    _reset_database()
    application = create_app(TestConfig)
    with application.app_context():
        import services

        services.seed_products()
        services.seed_manager()
    yield application
    _reset_database()


@pytest.fixture()
def client(app):
    """Возвращает тестовый HTTP-клиент."""
    return app.test_client()


@pytest.fixture()
def auth_client(client):
    """Возвращает клиент, авторизованный как менеджер."""
    client.post("/login", data={"login": "manager", "password": "manager123"})
    return client


def valid_payload(**overrides):
    """Формирует корректный набор полей заявки."""
    payload = {
        "client_name": "Иванов Иван",
        "phone": "+79991234567",
        "email": "ivanov@mail.ru",
        "amount": "600000",
        "term": "120",
        "comment": "Тестовая заявка",
    }
    payload.update(overrides)
    return payload
