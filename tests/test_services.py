"""Тесты бизнес-логики и обработки исключений."""
import pytest

from errors import ConflictError, NotFoundError
import services


def test_seed_products(app):
    with app.app_context():
        assert len(services.list_products()) == 4


def test_create_application_appears_in_list(app):
    with app.app_context():
        app_id = services.create_application(
            1,
            {
                "client_name": "Сидоров Олег",
                "phone": "+79130001122",
                "email": "sidorov@mail.ru",
                "amount": "50000",
                "term": "24",
                "comment": "",
            },
        )
        assert app_id == 1
        rows = services.list_applications()
        assert rows[0]["client_name"] == "Сидоров Олег"
        assert rows[0]["product_title"]


def test_get_application_not_found(app):
    with app.app_context():
        with pytest.raises(NotFoundError):
            services.get_application(999)


def test_product_not_found(app):
    with app.app_context():
        with pytest.raises(NotFoundError):
            services.get_product("abc")


def test_transition_new_to_in_work(app):
    with app.app_context():
        app_id = services.create_application(
            1,
            {
                "client_name": "Тестов Тест",
                "phone": "+79000000000",
                "email": "test@test.ru",
                "amount": "40000",
                "term": "12",
                "comment": "",
            },
        )
        manager = services.authenticate("manager", "manager123")
        updated = services.change_status(app_id, "in_work", manager["id"])
        assert updated["status"] == "in_work"
        assert updated["manager_id"] == manager["id"]


def test_transition_new_to_approved_denied(app):
    with app.app_context():
        app_id = services.create_application(
            1,
            {
                "client_name": "Тестов Тест",
                "phone": "+79000000000",
                "email": "test@test.ru",
                "amount": "40000",
                "term": "12",
                "comment": "",
            },
        )
        manager = services.authenticate("manager", "manager123")
        with pytest.raises(ConflictError):
            services.change_status(app_id, "approved", manager["id"])


def test_same_status_conflict(app):
    with app.app_context():
        app_id = services.create_application(
            1,
            {
                "client_name": "Тестов Тест",
                "phone": "+79000000000",
                "email": "test@test.ru",
                "amount": "40000",
                "term": "12",
                "comment": "",
            },
        )
        manager = services.authenticate("manager", "manager123")
        with pytest.raises(ConflictError):
            services.change_status(app_id, "new", manager["id"])


def test_audit_log_written(app):
    with app.app_context():
        import db

        app_id = services.create_application(
            1,
            {
                "client_name": "Тестов Тест",
                "phone": "+79000000000",
                "email": "test@test.ru",
                "amount": "40000",
                "term": "12",
                "comment": "",
            },
        )
        manager = services.authenticate("manager", "manager123")
        services.change_status(app_id, "in_work", manager["id"])
        row = db.query(
            "SELECT * FROM audit_log WHERE application_id = ?", (app_id,), one=True
        )
        assert row is not None
        assert row["action"] == "status:new->in_work"


def test_statistics(app):
    with app.app_context():
        stats = services.application_stats()
        assert stats["total"] == 0
        assert stats["new"] == 0


def test_authenticate_wrong(app):
    with app.app_context():
        from errors import ValidationError

        with pytest.raises(ValidationError):
            services.authenticate("manager", "wrong")
        with pytest.raises(ValidationError):
            services.authenticate("nobody", "x")
