import json

import pytest

from currency.payment_services import (
    PaymentServicesCatalog,
    PaymentServicesError,
)


def make_service(**overrides):
    service = {
        "id": "xpay",
        "name": "XPay",
        "url": "https://example.com/xpay",
        "markup_pct": 2.0,
        "fee_pct": 5.0,
        "fee_fixed_rub": 0,
        "min_rub": 0,
        "avg_minutes": 5,
        "rating": 4.6,
        "reviews": 87,
        "verified": True,
        "checked_at": "2026-12-16",
        "notes": "карта РФ",
    }
    service.update(overrides)
    return service


def write_services(tmp_path, rows):
    path = tmp_path / "services.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


def test_quote_calculates_total(tmp_path):
    catalog = PaymentServicesCatalog(
        write_services(tmp_path, [make_service()])
    )
    offers = catalog.quote(25, 100.0)
    assert len(offers) == 1
    offer = offers[0]
    assert offer["id"] == "xpay"
    assert offer["name"] == "XPay"
    assert offer["url"] == "https://example.com/xpay"
    assert offer["markup_pct"] == 2.0
    assert offer["fee_pct"] == 5.0
    assert offer["rate_rub"] == pytest.approx(102.0)
    assert offer["cost_rub"] == pytest.approx(2550.0)
    assert offer["fee_rub"] == pytest.approx(127.5)
    assert offer["total_rub"] == pytest.approx(2677.5)
    assert offer["diff_best_rub"] == 0.0
    assert offer["diff_best_pct"] == 0.0
    assert offer["rating"] == 4.6
    assert offer["reviews"] == 87
    assert offer["verified"] is True
    assert offer["avg_minutes"] == 5
    assert offer["checked_at"] == "2026-12-16"
    assert offer["notes"] == "карта РФ"


def test_quote_adds_fixed_fee(tmp_path):
    catalog = PaymentServicesCatalog(
        write_services(tmp_path, [make_service(fee_fixed_rub=10)])
    )
    offer = catalog.quote(10, 100.0)[0]
    assert offer["fee_rub"] == pytest.approx(61.0)
    assert offer["total_rub"] == pytest.approx(1081.0)


def test_quote_sorts_by_total_then_rating(tmp_path):
    rows = [
        make_service(
            id="slow", name="Slow", markup_pct=5.0, fee_pct=0.0, rating=4.9
        ),
        make_service(id="a", name="A", markup_pct=1.0, fee_pct=0.0, rating=4.0),
        make_service(id="b", name="B", markup_pct=1.0, fee_pct=0.0, rating=4.8),
        make_service(
            id="c", name="C", markup_pct=1.0, fee_pct=0.0, rating=None
        ),
    ]
    catalog = PaymentServicesCatalog(write_services(tmp_path, rows))
    offers = catalog.quote(10, 100.0)
    assert [offer["id"] for offer in offers] == ["b", "a", "c", "slow"]
    assert offers[0]["diff_best_rub"] == 0.0
    assert offers[1]["diff_best_rub"] == 0.0
    assert offers[3]["diff_best_rub"] == pytest.approx(40.0)
    assert offers[3]["diff_best_pct"] == pytest.approx(4.0)


def test_quote_filters_by_min_amount(tmp_path):
    rows = [
        make_service(id="cheap", name="Cheap", min_rub=100),
        make_service(id="min", name="Min", min_rub=500),
    ]
    catalog = PaymentServicesCatalog(write_services(tmp_path, rows))
    offers = catalog.quote(3, 100.0)
    assert [offer["id"] for offer in offers] == ["cheap"]
    assert catalog.quote(1, 10.0) == []


def test_catalog_missing_file(tmp_path):
    with pytest.raises(PaymentServicesError, match="catalog_unavailable"):
        PaymentServicesCatalog(tmp_path / "missing.json")


def test_catalog_broken_json(tmp_path):
    path = tmp_path / "services.json"
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(PaymentServicesError, match="catalog_unavailable"):
        PaymentServicesCatalog(path)


def test_catalog_rejects_non_list(tmp_path):
    path = tmp_path / "services.json"
    path.write_text('{"id": "xpay"}', encoding="utf-8")
    with pytest.raises(PaymentServicesError, match="catalog_invalid"):
        PaymentServicesCatalog(path)


def test_catalog_skips_invalid_rows(tmp_path):
    rows = [
        "not a dict",
        {"id": "", "name": "No id"},
        {"id": "no-name", "name": ""},
        {"id": "bad-price", "name": "Bad", "markup_pct": "oops"},
        {"name": "No id key"},
        make_service(id="no-rating", name="No rating", rating=None),
    ]
    catalog = PaymentServicesCatalog(write_services(tmp_path, rows))
    assert [service["id"] for service in catalog.services] == ["no-rating"]
    assert catalog.services[0]["rating"] is None
    assert catalog.services[0]["verified"] is True
