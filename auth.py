"""Модуль аутентификации и разграничения прав доступа."""
from functools import wraps

from flask import g, redirect, session, url_for

from errors import AuthError, ForbiddenError
import services


def login_manager(manager):
    """Сохраняет идентификатор менеджера в сессии."""
    session.clear()
    session["manager_id"] = manager["id"]
    session["manager_name"] = manager["full_name"]
    session["manager_role"] = manager["role"]


def logout_manager():
    """Очищает сессию."""
    session.clear()


def current_manager():
    """Возвращает текущего менеджера или None."""
    if "manager" not in g:
        manager_id = session.get("manager_id")
        if manager_id is None:
            g.manager = None
        else:
            try:
                g.manager = services.get_manager(manager_id)
            except Exception:
                g.manager = None
    return g.manager


def login_required(view):
    """Декоратор: требует аутентификации."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_manager() is None:
            if g.get("api_request"):
                raise AuthError("Требуется авторизация")
            return redirect(url_for("web.login", next="admin"))
        return view(*args, **kwargs)

    return wrapper


def role_required(*roles):
    """Декоратор: требует одну из указанных ролей."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            manager = current_manager()
            if manager is None:
                if g.get("api_request"):
                    raise AuthError("Требуется авторизация")
                return redirect(url_for("web.login", next="admin"))
            if manager["role"] not in roles:
                raise ForbiddenError("Недостаточно прав для этой операции")
            return view(*args, **kwargs)

        return wrapper

    return decorator
