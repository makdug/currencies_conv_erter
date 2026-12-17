from currency.cache import JsonCache
from currency.csv_provider import CsvRateProvider
from currency.factory import create_service, create_storage
from currency.payment_services import PaymentServicesCatalog


def make_files(tmp_path):
    csv_path = tmp_path / "rates.csv"
    csv_path.write_text(
        "base,quote,rate\nUSD,EUR,1.0\nUSD,RUB,100\n",
        encoding="utf-8",
    )
    services_path = tmp_path / "services.json"
    services_path.write_text(
        '[{"id": "xpay", "name": "XPay", '
        '"markup_pct": 2, "fee_pct": 5}]',
        encoding="utf-8",
    )
    return csv_path, services_path


def test_create_storage_json(monkeypatch, tmp_path):
    monkeypatch.delenv("MONGO_URL", raising=False)
    monkeypatch.setenv("CACHE_PATH", str(tmp_path / "cache.json"))
    storage = create_storage()
    assert isinstance(storage, JsonCache)


def test_create_storage_mongo(monkeypatch):
    class FakeMongo:
        def __init__(self, url, db):
            self.url = url
            self.db = db

    monkeypatch.setenv("MONGO_URL", "mongodb://test")
    monkeypatch.setenv("MONGO_DB", "testdb")
    monkeypatch.setattr("currency.factory.MongoCache", FakeMongo)
    storage = create_storage()
    assert isinstance(storage, FakeMongo)
    assert storage.url == "mongodb://test"
    assert storage.db == "testdb"


def test_create_service(monkeypatch, tmp_path):
    csv_path, services_path = make_files(tmp_path)
    monkeypatch.setenv("CSV_RATES_PATH", str(csv_path))
    monkeypatch.setenv("PAYMENT_SERVICES_PATH", str(services_path))
    monkeypatch.setenv("CACHE_PATH", str(tmp_path / "cache.json"))
    monkeypatch.delenv("MONGO_URL", raising=False)

    service = create_service()
    assert isinstance(service.provider, CsvRateProvider)
    assert isinstance(service.catalog, PaymentServicesCatalog)
    assert isinstance(service.cache, JsonCache)
    result = service.get_services("EUR", "25")
    assert result["base_rate_rub"] == 100.0
    offer = result["offers"][0]
    assert offer["id"] == "xpay"
    assert offer["total_rub"] == 2677.5
