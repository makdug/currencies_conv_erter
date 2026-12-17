import pytest
from mongomock import MongoClient

from currency.cache import JsonCache, MongoCache


def test_json_cache_roundtrip(tmp_path):
    cache = JsonCache(tmp_path / "cache.json")
    assert cache.get_rates() is None
    assert cache.info()["has_rates"] is False

    cache.save_rates(
        {
            "pairs": {"EURUSD": {"rate": 1.1}},
            "fetched_at": "2026-12-16T00:00:00Z",
        }
    )

    assert cache.get_rates()["pairs"]["EURUSD"]["rate"] == 1.1
    info = cache.info()
    assert info["has_rates"] is True
    assert info["backend"] == "json"
    assert info["path"].endswith("cache.json")


def test_json_cache_ignores_broken_json(tmp_path):
    path = tmp_path / "cache.json"
    path.write_text("{broken", encoding="utf-8")
    cache = JsonCache(path)
    assert cache.get_rates() is None


def test_json_cache_removes_temp_file_on_error(tmp_path, monkeypatch):
    cache = JsonCache(tmp_path / "cache.json")

    def fail_replace(*args, **kwargs):
        raise OSError("disk is full")

    monkeypatch.setattr("currency.cache.os.replace", fail_replace)
    with pytest.raises(OSError):
        cache.save_rates({"pairs": {}})
    assert list(tmp_path.glob("*.tmp")) == []


def test_mongo_cache_roundtrip():
    cache = MongoCache(
        "mongodb://localhost",
        client=MongoClient(),
    )
    assert cache.get_rates() is None

    cache.save_rates({"fetched_at": "2026-12-16T00:00:00Z"})

    assert cache.get_rates()["fetched_at"] == "2026-12-16T00:00:00Z"
    info = cache.info()
    assert info["has_rates"] is True
    assert info["backend"] == "mongodb"


def test_mongo_cache_uses_default_client(monkeypatch):
    client = MongoClient()

    def fake_client(url):
        assert url == "mongodb://example"
        return client

    monkeypatch.setattr("currency.cache.MongoClient", fake_client)
    cache = MongoCache("mongodb://example")
    assert cache.client is client
    assert cache.info()["has_rates"] is False
