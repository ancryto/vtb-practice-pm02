"""Централизованная обработка исключений приложения."""
import logging

from flask import jsonify, render_template, request

logger = logging.getLogger("vtb")


class AppError(Exception):
    """Базовое прикладное исключение."""

    status_code = 500
    message = "Внутренняя ошибка приложения"

    def __init__(self, message=None, status_code=None, payload=None):
        super().__init__(message or self.message)
        if message:
            self.message = message
        if status_code is not None:
            self.status_code = status_code
        self.payload = payload or {}

    def to_dict(self):
        """Сериализует ошибку в словарь для API."""
        data = {"error": self.message, "code": self.status_code}
        data.update(self.payload)
        return data


class ValidationError(AppError):
    """Ошибка валидации входных данных."""

    status_code = 400
    message = "Некорректные входные данные"


class NotFoundError(AppError):
    """Запрошенный объект не найден."""

    status_code = 404
    message = "Объект не найден"


class AuthError(AppError):
    """Ошибка аутентификации или авторизации."""

    status_code = 401
    message = "Требуется авторизация"


class ForbiddenError(AppError):
    """Недостаточно прав для выполнения операции."""

    status_code = 403
    message = "Недостаточно прав"


class ConflictError(AppError):
    """Конфликт состояния объекта."""

    status_code = 409
    message = "Конфликт состояния объекта"


def _wants_json():
    """Определяет, ожидает ли клиент JSON-ответ."""
    if request.path.startswith("/api/"):
        return True
    return request.accept_mimetypes.best == "application/json"


def register_error_handlers(app):
    """Регистрирует обработчики ошибок в приложении."""

    @app.errorhandler(AppError)
    def handle_app_error(error):
        logger.warning("Прикладная ошибка %s: %s", error.status_code, error.message)
        if _wants_json():
            return jsonify(error.to_dict()), error.status_code
        return (
            render_template(
                "error.html",
                code=error.status_code,
                title=error.message,
                detail="Операция отклонена. Проверьте введённые данные.",
            ),
            error.status_code,
        )

    @app.errorhandler(404)
    def handle_404(error):
        if _wants_json():
            return jsonify({"error": "Страница не найдена", "code": 404}), 404
        return (
            render_template(
                "error.html",
                code=404,
                title="Страница не найдена",
                detail="Запрошенный адрес не существует.",
            ),
            404,
        )

    @app.errorhandler(500)
    def handle_500(error):
        logger.exception("Необработанная ошибка: %s", error)
        if _wants_json():
            return jsonify({"error": "Внутренняя ошибка сервера", "code": 500}), 500
        return (
            render_template(
                "error.html",
                code=500,
                title="Внутренняя ошибка сервера",
                detail="Обратитесь к администратору.",
            ),
            500,
        )
