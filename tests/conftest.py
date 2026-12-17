import json
from datetime import datetime, timezone

import pytest

from currency.cache import JsonCache
from currency.payment_services import PaymentServicesCatalog
from currency.service import RateService


class FakeProvider:
    source_name = "csv"

    def __init__(self, pairs=None, error=None):
        self.pairs = pairs or {}
        self.error = error
        self.calls = []

    def fetch_grouped(self, day=None):
        self.calls.append(("grouped", day))
        if self.error:
            raise self.error
        return self.pairs


SERVICES = [
    {
        "id": "xpay",
        "name": "XPay",
        "url": "https://example.com/xpay",
        "markup_pct": 2.0,
        "fee_pct": 5.0,
        "fee_fixed_rub": 0,
        "min_rub": 100,
        "avg_minutes": 5,
        "rating": 4.6,
        "reviews": 87,
        "verified": True,
        "checked_at": "2026-12-16",
        "notes": "карта РФ, возврат при сбое",
    },
    {
        "id": "paybot",
        "name": "ОплатиБот",
        "url": "https://example.com/paybot",
        "markup_pct": 1.0,
        "fee_pct": 8.0,
        "fee_fixed_rub": 0,
        "min_rub": 500,
        "avg_minutes": 60,
        "rating": None,
        "reviews": 0,
        "verified": False,
        "checked_at": "2026-12-14",
        "notes": "мало отзывов",
    },
]


@pytest.fixture
def fixed_now():
    return datetime(2026, 12, 16, 0, 42, tzinfo=timezone.utc)


@pytest.fixture
def cache(tmp_path):
    return JsonCache(tmp_path / "cache.json")


@pytest.fixture
def pairs():
    return {
        "EURUSD": {"rate": 1.0},
        "USDRUB": {"rate": 100.0},
        "USDJPY": {"rate": 150.0},
        "GBPUSD": {"rate": 1.25},
    }


@pytest.fixture
def provider(pairs):
    return FakeProvider(pairs=pairs)


@pytest.fixture
def catalog(tmp_path):
    path = tmp_path / "services.json"
    path.write_text(json.dumps(SERVICES), encoding="utf-8")
    return PaymentServicesCatalog(path)


@pytest.fixture
def service(provider, cache, catalog, fixed_now):
    return RateService(
        provider=provider,
        cache=cache,
        catalog=catalog,
        rates_ttl=300,
        now=lambda: fixed_now,
    )
