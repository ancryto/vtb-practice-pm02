"""Модульные тесты валидаторов."""
import pytest

from errors import ValidationError
import validators as v


class TestClientName:
    def test_valid(self):
        assert v.validate_client_name(" Иванов Иван ") == "Иванов Иван"

    def test_empty(self):
        with pytest.raises(ValidationError):
            v.validate_client_name("")

    def test_digits(self):
        with pytest.raises(ValidationError):
            v.validate_client_name("Иванов 123")

    def test_too_long(self):
        with pytest.raises(ValidationError):
            v.validate_client_name("А" * 101)

    def test_digits_and_dash(self):
        assert v.validate_client_name("Петров-Водкин Пётр") == "Петров-Водкин Пётр"


class TestPhone:
    @pytest.mark.parametrize(
        "raw,expected",
        [
            ("+79991234567", "+79991234567"),
            ("8 (999) 123-45-67", "89991234567"),
            ("79991234567", "79991234567"),
        ],
    )
    def test_valid(self, raw, expected):
        assert v.validate_phone(raw) == expected

    def test_too_short(self):
        with pytest.raises(ValidationError):
            v.validate_phone("123")

    def test_letters(self):
        with pytest.raises(ValidationError):
            v.validate_phone("+7999abc4567")

    def test_empty(self):
        with pytest.raises(ValidationError):
            v.validate_phone("")


class TestEmail:
    def test_valid(self):
        assert v.validate_email("user@bank.ru") == "user@bank.ru"

    @pytest.mark.parametrize("bad", ["user@", "user.ru", "@bank.ru", "user @bank.ru"])
    def test_invalid(self, bad):
        with pytest.raises(ValidationError):
            v.validate_email(bad)


class TestAmount:
    def test_valid(self):
        assert v.validate_amount("500000") == 500000

    def test_zero(self):
        with pytest.raises(ValidationError):
            v.validate_amount("0")

    def test_negative(self):
        with pytest.raises(ValidationError):
            v.validate_amount("-1000")

    def test_text(self):
        with pytest.raises(ValidationError):
            v.validate_amount("много")

    def test_over_limit(self):
        with pytest.raises(ValidationError):
            v.validate_amount("999999999999")

    def test_min_amount_product(self):
        product = {"min_amount": 100000, "terms": 84}
        with pytest.raises(ValidationError):
            v.validate_amount("50000", product)

    def test_min_amount_product_ok(self):
        product = {"min_amount": 100000, "terms": 84}
        assert v.validate_amount("150000", product) == 150000


class TestTerm:
    def test_valid(self):
        assert v.validate_term("12") == 12

    def test_zero(self):
        with pytest.raises(ValidationError):
            v.validate_term("0")

    def test_over_360(self):
        with pytest.raises(ValidationError):
            v.validate_term("400")

    def test_product_limit(self):
        with pytest.raises(ValidationError):
            v.validate_term("100", {"min_amount": 0, "terms": 84})


class TestStatus:
    def test_valid(self):
        assert v.validate_status("in_work") == "in_work"

    def test_invalid(self):
        with pytest.raises(ValidationError):
            v.validate_status("deleted")

    def test_comment_too_long(self):
        with pytest.raises(ValidationError):
            v.validate_comment("я" * 501)

    def test_password_short(self):
        with pytest.raises(ValidationError):
            v.validate_password("123")

    def test_login_invalid(self):
        with pytest.raises(ValidationError):
            v.validate_login("a")
