import pytest

from currency.service import ServiceError
from server import create_app


class FakeCache:
    def info(self):
        return {"has_rates": True}


class FakeService:
    def __init__(self):
        self.cache = FakeCache()
        self.provider_name = "csv"

    def get_currencies(self):
        return [
            {
                "code": "USD",
                "name_en": "United States dollar",
                "name_ru": "Доллар США",
            }
        ]

    def get_services(self, currency="EUR", amount="25", verified=False):
        if currency == "BAD":
            raise ServiceError("Плохая валюта", "invalid_currency", 400)
        return {
            "currency": currency,
            "amount": float(amount),
            "verified": verified,
            "offers": [{"id": "xpay", "total_rub": 2677.5}],
        }


@pytest.fixture
def client():
    app = create_app(service=FakeService())
    app.config.update(TESTING=True)
    return app.test_client()


def test_index_returns_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "pay dash" in response.get_data(as_text=True)


def test_currencies(client):
    response = client.get("/api/currencies")
    assert response.status_code == 200
    assert response.get_json()["currencies"][0]["code"] == "USD"


def test_services_default(client):
    response = client.get("/api/services")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["currency"] == "EUR"
    assert payload["amount"] == 25.0
    assert payload["verified"] is False
    assert payload["offers"][0]["id"] == "xpay"


def test_services_params(client):
    response = client.get(
        "/api/services?currency=USD&amount=10&verified=1"
    )
    payload = response.get_json()
    assert payload["currency"] == "USD"
    assert payload["amount"] == 10.0
    assert payload["verified"] is True


def test_services_error(client):
    response = client.get("/api/services?currency=BAD")
    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_currency"


def test_health(client):
    response = client.get("/api/health")
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["provider"] == "csv"
    assert payload["cache"]["has_rates"] is True


def test_health_without_cache():
    class NoCacheService:
        pass

    app = create_app(service=NoCacheService())
    app.config.update(TESTING=True)
    response = app.test_client().get("/api/health")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["cache"] == {}
    assert payload["provider"] == "csv"
