from datetime import timezone

import pytest

from conftest import FakeProvider
from currency.catalog import CURRENCIES
from currency.errors import ProviderError
from currency.service import RateService, ServiceError, as_iso, utc_now


def test_utc_now_and_as_iso():
    moment = utc_now()
    assert moment.tzinfo is timezone.utc
    assert as_iso(moment).endswith("Z")


def test_get_currencies(service):
    assert service.get_currencies() is CURRENCIES


def test_provider_name(service):
    assert service.provider_name == "csv"


def test_get_services_returns_offers(service):
    result = service.get_services("EUR", "25")
    assert result["currency"] == "EUR"
    assert result["amount"] == 25.0
    assert result["base_rate_rub"] == pytest.approx(100.0)
    assert result["stale"] is False
    assert result["source"] == "csv"
    assert result["fetched_at"] == "2026-12-16T00:42:00Z"
    offers = result["offers"]
    assert [offer["id"] for offer in offers] == ["xpay", "paybot"]
    first = offers[0]
    assert first["rate_rub"] == pytest.approx(102.0)
    assert first["cost_rub"] == pytest.approx(2550.0)
    assert first["fee_rub"] == pytest.approx(127.5)
    assert first["total_rub"] == pytest.approx(2677.5)
    assert first["diff_best_rub"] == 0.0
    assert first["diff_best_pct"] == 0.0
    second = offers[1]
    assert second["total_rub"] == pytest.approx(2727.0)
    assert second["diff_best_rub"] == pytest.approx(49.5)
    assert second["diff_best_pct"] == pytest.approx(1.8)


def test_get_services_uses_cache(service, provider):
    service.get_services("EUR", "25")
    assert len(provider.calls) == 1
    service.get_services("EUR", "10")
    assert len(provider.calls) == 1


def test_get_services_rub_base(service):
    result = service.get_services("rub", "1000")
    assert result["currency"] == "RUB"
    assert result["base_rate_rub"] == 1.0
    assert [offer["id"] for offer in result["offers"]] == ["xpay", "paybot"]


def test_get_services_verified_filter(service):
    result = service.get_services("EUR", "25", verified=True)
    assert [offer["id"] for offer in result["offers"]] == ["xpay"]


def test_get_services_invalid_currency(service):
    with pytest.raises(ServiceError) as error:
        service.get_services("AAA", "25")
    assert error.value.code == "invalid_currency"
    assert error.value.status == 400


@pytest.mark.parametrize("amount", ["abc", "0", "-5", "nan"])
def test_get_services_invalid_amount(service, amount):
    with pytest.raises(ServiceError) as error:
        service.get_services("EUR", amount)
    assert error.value.code == "invalid_amount"


def test_get_services_without_ruble_rate(cache, catalog, fixed_now):
    provider = FakeProvider(pairs={"USDJPY": {"rate": 150.0}})
    service = RateService(
        provider=provider,
        cache=cache,
        catalog=catalog,
        now=lambda: fixed_now,
    )
    with pytest.raises(ServiceError) as error:
        service.get_services("EUR", "25")
    assert error.value.code == "rates_unavailable"
    assert error.value.status == 503


def test_get_services_provider_error_without_cache(
    cache, catalog, fixed_now
):
    provider = FakeProvider(error=ProviderError("network"))
    service = RateService(
        provider=provider,
        cache=cache,
        catalog=catalog,
        now=lambda: fixed_now,
    )
    with pytest.raises(ServiceError) as error:
        service.get_services("EUR", "25")
    assert error.value.code == "rates_unavailable"


def test_get_services_empty_pairs(cache, catalog, fixed_now):
    provider = FakeProvider(pairs={})
    service = RateService(
        provider=provider,
        cache=cache,
        catalog=catalog,
        now=lambda: fixed_now,
    )
    with pytest.raises(ServiceError) as error:
        service.get_services("EUR", "25")
    assert error.value.code == "rates_unavailable"


def test_get_services_stale_cache(service, provider):
    service.get_services("EUR", "25")
    service.rates_ttl = 0
    provider.error = ProviderError("network")
    result = service.get_services("EUR", "25")
    assert result["stale"] is True
    assert result["source"] == "cache"
    assert result["base_rate_rub"] == pytest.approx(100.0)


def test_fresh_handles_bad_timestamps(service):
    assert service._fresh(None, 300) is False
    assert service._fresh("", 300) is False
    assert service._fresh("not-a-date", 300) is False
    assert service._fresh("2026-12-16T00:42:00Z", 300) is True


def test_find_rate_skips_zero_rate_pairs():
    pairs = {
        "EURUSD": {"rate": 1.0},
        "USDRUB": {"rate": 100.0},
        "ZERO": {"rate": 0},
    }
    rate, path = RateService._find_rate(pairs, "EUR", "RUB")
    assert rate == pytest.approx(100.0)
    assert path == ["EUR", "USD", "RUB"]


def test_find_rate_returns_none_when_no_path():
    rate, path = RateService._find_rate(
        {"USDJPY": {"rate": 150.0}}, "EUR", "RUB"
    )
    assert rate is None
    assert path is None
