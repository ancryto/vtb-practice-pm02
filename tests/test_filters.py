"""Тесты фильтрации, поиска и CSV-экспорта (производственная практика)."""
import io
import csv

import pytest

from conftest import valid_payload
from errors import ValidationError
import services
from validators import validate_date


def _create(client, **overrides):
    response = client.post(
        "/product/2/apply", data=valid_payload(**overrides), follow_redirects=False
    )
    assert response.status_code == 302


class TestValidateDate:
    def test_empty_ok(self):
        assert validate_date("") == ""

    def test_valid_ok(self):
        assert validate_date("2026-12-16") == "2026-12-16"

    def test_invalid_format(self):
        with pytest.raises(ValidationError):
            validate_date("16.12.2026")

    def test_impossible_date(self):
        with pytest.raises(ValidationError):
            validate_date("2026-13-40")


class TestServiceFilters:
    def test_search_by_name(self, app, client):
        with app.app_context():
            _create(client, client_name="Иванов Иван")
            _create(client, client_name="Петров Пётр")
            rows = services.list_applications(query="Иванов")
            assert len(rows) == 1
            assert rows[0]["client_name"] == "Иванов Иван"

    def test_search_by_phone(self, app, client):
        with app.app_context():
            _create(client, phone="+79990001122")
            assert services.list_applications(query="0001122")

    def test_filter_by_product(self, app, client):
        with app.app_context():
            _create(client, product_id=2)
            rows = services.list_applications(product_id=2)
            assert len(rows) == 1

    def test_date_range(self, app, client):
        with app.app_context():
            _create(client)
            assert services.list_applications(date_from="2000-01-01", date_to="2100-12-31")
            assert not services.list_applications(date_to="2000-12-31")

    def test_combined_filters(self, app, client):
        with app.app_context():
            _create(client, client_name="Иванов Иван")
            _create(client, client_name="Петров Пётр")
            rows = services.list_applications(status="new", query="Петров", product_id=2)
            assert len(rows) == 1
            assert rows[0]["client_name"] == "Петров Пётр"


class TestAdminFilters:
    def test_search_on_page(self, auth_client, app):
        with app.app_context():
            _create(auth_client, client_name="Иванов Иван")
            _create(auth_client, client_name="Петров Пётр")
        response = auth_client.get("/admin?q=Петров")
        assert response.status_code == 200
        assert "Петров Пётр".encode() in response.data
        assert "Иванов Иван".encode() not in response.data

    def test_filter_form_displayed(self, auth_client):
        response = auth_client.get("/admin")
        assert response.status_code == 200
        assert "Применить".encode() in response.data
        assert "Выгрузить CSV".encode() in response.data

    def test_invalid_date_400(self, auth_client):
        response = auth_client.get("/admin?date_from=bad")
        assert response.status_code == 400


class TestCsvExport:
    def test_requires_auth(self, client):
        response = client.get("/admin/export.csv")
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]

    def test_export_rows(self, auth_client, app):
        with app.app_context():
            _create(auth_client, client_name="Иванов Иван")
        response = auth_client.get("/admin/export.csv")
        assert response.status_code == 200
        assert response.mimetype == "text/csv"
        text = response.data.decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(text), delimiter=";"))
        assert rows[0][:3] == ["ID", "Клиент", "Телефон"]
        assert len(rows) == 2
        assert rows[1][1] == "Иванов Иван"

    def test_export_honours_filter(self, auth_client, app):
        with app.app_context():
            _create(auth_client, client_name="Иванов Иван")
            _create(auth_client, client_name="Петров Пётр")
        response = auth_client.get("/admin/export.csv?q=Петров")
        rows = list(csv.reader(io.StringIO(response.data.decode("utf-8-sig")), delimiter=";"))
        assert len(rows) == 2
        assert rows[1][1] == "Петров Пётр"


class TestApiFilters:
    def test_api_search(self, auth_client):
        _create(auth_client, client_name="Иванов Иван")
        _create(auth_client, client_name="Петров Пётр")
        response = auth_client.get("/api/applications?q=Петров")
        assert response.status_code == 200
        data = response.get_json()
        assert data["count"] == 1
        assert data["items"][0]["client_name"] == "Петров Пётр"

    def test_api_product_filter(self, auth_client):
        auth_client.post(
            "/product/1/apply",
            data=valid_payload(amount="60000", term="12"),
            follow_redirects=False,
        )
        response = auth_client.get("/api/applications?product=1")
        assert response.status_code == 200
        assert response.get_json()["count"] == 1

    def test_api_invalid_date(self, auth_client):
        response = auth_client.get("/api/applications?date_from=bad")
        assert response.status_code == 400
        assert "error" in response.get_json()
