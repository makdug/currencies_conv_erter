import pytest

from currency.csv_provider import CsvRateProvider
from currency.errors import ProviderError


def write_csv(tmp_path, text):
    path = tmp_path / "rates.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_csv_provider_loads_pairs(tmp_path):
    path = write_csv(
        tmp_path,
        "base,quote,rate\nUSD,EUR,0.9\nUSD,GBP,0.8\n",
    )
    provider = CsvRateProvider(path)
    assert provider.source_name == "csv"
    assert provider.fetch_grouped()["USDEUR"]["rate"] == 0.9
    assert provider.fetch_grouped("2026-12-16")["USDGBP"]["rate"] == 0.8


def test_csv_provider_missing_file(tmp_path):
    with pytest.raises(ProviderError, match="csv_not_found"):
        CsvRateProvider(tmp_path / "missing.csv")


def test_csv_provider_invalid_number(tmp_path):
    path = write_csv(
        tmp_path,
        "base,quote,rate\nUSD,EUR,not-a-number\n",
    )
    with pytest.raises(ProviderError, match="csv_invalid"):
        CsvRateProvider(path)


def test_csv_provider_skips_bad_rows(tmp_path):
    path = write_csv(
        tmp_path,
        "base,quote,rate\n"
        "USD,EUR,\n"
        ",GBP,1.2\n"
        "EUR,,1.1\n"
        "USD,CHF,0\n"
        "USD,JPY,150\n",
    )
    provider = CsvRateProvider(path)
    assert sorted(provider.pairs) == ["USDJPY"]
