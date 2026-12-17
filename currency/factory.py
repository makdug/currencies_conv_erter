import os

from .cache import JsonCache, MongoCache
from .csv_provider import CsvRateProvider
from .payment_services import PaymentServicesCatalog
from .service import RateService


def create_storage():
    mongo_url = os.getenv("MONGO_URL")
    if mongo_url:
        return MongoCache(
            mongo_url,
            os.getenv("MONGO_DB", "pay_dash"),
        )
    return JsonCache(os.getenv("CACHE_PATH", "data/cache.json"))


def create_service():
    provider = CsvRateProvider(
        os.getenv("CSV_RATES_PATH", "currency/rates.csv")
    )
    catalog = PaymentServicesCatalog(
        os.getenv(
            "PAYMENT_SERVICES_PATH", "currency/payment_services.json"
        )
    )
    return RateService(
        provider=provider,
        cache=create_storage(),
        catalog=catalog,
        rates_ttl=int(os.getenv("RATES_TTL", "60")),
    )
