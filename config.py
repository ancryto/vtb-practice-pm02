"""Конфигурация приложения «ВТБ. Заявка на банковский продукт»."""
import os
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEST_DB = os.path.join(tempfile.gettempdir(), "vtb_practice_test.db")


class Config:
    """Базовая конфигурация."""

    SECRET_KEY = os.environ.get("APP_SECRET_KEY", "practice-pm02-vtb-secret")
    DATABASE = os.environ.get("APP_DATABASE", os.path.join(BASE_DIR, "instance", "app.db"))
    DEBUG = False
    TESTING = False
    LOG_LEVEL = "INFO"


class TestConfig(Config):
    """Конфигурация для тестов: отдельная временная БД."""

    TESTING = True
    DATABASE = TEST_DB
    LOG_LEVEL = "CRITICAL"
