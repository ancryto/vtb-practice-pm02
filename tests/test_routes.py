"""Интеграционные тесты HTTP-маршрутов и API."""
from conftest import valid_payload


class TestPublicPages:
    def test_index_ok(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "Банковские продукты".encode() in response.data

    def test_product_card_ok(self, client):
        response = client.get("/product/2")
        assert response.status_code == 200
        assert "Ипотека".encode() in response.data

    def test_product_card_404(self, client):
        response = client.get("/product/999")
        assert response.status_code == 404

    def test_unknown_page_404(self, client):
        response = client.get("/no-such-page")
        assert response.status_code == 404


class TestApplicationForm:
    def test_create_ok(self, client, app):
        response = client.post(
            "/product/2/apply", data=valid_payload(), follow_redirects=False
        )
        assert response.status_code == 302
        assert "/success/" in response.headers["Location"]
        with app.app_context():
            import services

            rows = services.list_applications()
            assert len(rows) == 1
            assert rows[0]["status"] == "new"

    def test_empty_form(self, client):
        response = client.post("/product/2/apply", data={})
        assert response.status_code == 400

    def test_bad_phone(self, client):
        response = client.post(
            "/product/2/apply", data=valid_payload(phone="123")
        )
        assert response.status_code == 400

    def test_bad_email(self, client):
        response = client.post(
            "/product/2/apply", data=valid_payload(email="ivanov@")
        )
        assert response.status_code == 400

    def test_amount_below_min(self, client):
        response = client.post(
            "/product/2/apply", data=valid_payload(amount="1000")
        )
        assert response.status_code == 400

    def test_term_above_max(self, client):
        response = client.post(
            "/product/2/apply", data=valid_payload(term="999")
        )
        assert response.status_code == 400

    def test_xss_in_comment_escaped(self, client, app):
        payload = valid_payload(comment="<script>alert(1)</script>")
        response = client.post("/product/2/apply", data=payload, follow_redirects=True)
        assert response.status_code == 200
        assert b"<script>alert(1)</script>" not in response.data


class TestAuth:
    def test_admin_redirects_anonymous(self, client):
        response = client.get("/admin")
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]

    def test_login_ok(self, client):
        response = client.post(
            "/login", data={"login": "manager", "password": "manager123"}
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/admin")

    def test_login_wrong_password(self, client):
        response = client.post(
            "/login", data={"login": "manager", "password": "wrong"}
        )
        assert response.status_code == 401

    def test_admin_after_login(self, auth_client):
        response = auth_client.get("/admin")
        assert response.status_code == 200
        assert "Панель менеджера".encode() in response.data


class TestStatusFlow:
    def _create(self, client):
        client.post("/product/2/apply", data=valid_payload())
        return 1

    def test_change_status_ok(self, auth_client, app):
        app_id = self._create(auth_client)
        response = auth_client.post(
            "/admin/application/%d/status" % app_id,
            data={"status": "in_work"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        with app.app_context():
            import services

            assert services.get_application(app_id)["status"] == "in_work"

    def test_invalid_transition(self, auth_client, app):
        app_id = self._create(auth_client)
        response = auth_client.post(
            "/admin/application/%d/status" % app_id,
            data={"status": "approved"},
            follow_redirects=True,
        )
        assert response.status_code == 200
        with app.app_context():
            import services

            assert services.get_application(app_id)["status"] == "new"

    def test_invalid_status_value(self, auth_client, app):
        """Недопустимый статус не меняет заявку: форма отдаёт редирект с ошибкой."""
        app_id = self._create(auth_client)
        response = auth_client.post(
            "/admin/application/%d/status" % app_id, data={"status": "hacked"}
        )
        assert response.status_code == 302
        with app.app_context():
            import services

            assert services.get_application(app_id)["status"] == "new"


class TestApi:
    def test_products_list(self, client):
        response = client.get("/api/products")
        assert response.status_code == 200
        data = response.get_json()
        assert data["count"] == 4
        assert len(data["items"]) == 4

    def test_health(self, client):
        response = client.get("/api/health")
        assert response.get_json()["status"] == "ok"

    def test_create_via_api(self, client):
        payload = valid_payload(product_id=2)
        response = client.post("/api/applications", json=payload)
        assert response.status_code == 201
        assert response.get_json()["status"] == "new"

    def test_create_via_api_invalid(self, client):
        payload = valid_payload(product_id=2, phone="x")
        response = client.post("/api/applications", json=payload)
        assert response.status_code == 400
        assert "error" in response.get_json()

    def test_applications_requires_auth(self, client):
        response = client.get("/api/applications")
        assert response.status_code == 401

    def test_applications_after_login(self, auth_client):
        auth_client.post("/api/applications", json=valid_payload(product_id=2))
        response = auth_client.get("/api/applications")
        assert response.status_code == 200
        assert response.get_json()["count"] == 1

    def test_stats(self, auth_client):
        response = auth_client.get("/api/stats")
        assert response.status_code == 200
        assert "stats" in response.get_json()

    def test_product_not_found(self, client):
        response = client.get("/api/products/999")
        assert response.status_code == 404
