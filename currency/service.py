import math
from datetime import datetime, timezone

from .catalog import CURRENCIES, CURRENCY_BY_CODE
from .errors import ProviderError


class ServiceError(Exception):
    def __init__(self, message, code="bad_request", status=400):
        super().__init__(message)
        self.code = code
        self.status = status


def utc_now():
    return datetime.now(timezone.utc)


def as_iso(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class RateService:
    """Курсы, кэш и итоговые цены сервисов оплаты."""

    def __init__(
        self,
        provider,
        cache,
        catalog,
        rates_ttl=300,
        now=utc_now,
    ):
        self.provider = provider
        self.cache = cache
        self.catalog = catalog
        self.rates_ttl = rates_ttl
        self.now = now

    @property
    def provider_name(self):
        return getattr(self.provider, "source_name", "csv")

    def get_currencies(self):
        return CURRENCIES

    def get_services(self, currency="EUR", amount="25", verified=False):
        currency = currency.upper()
        if currency not in CURRENCY_BY_CODE:
            raise ServiceError("Неизвестная валюта", "invalid_currency")
        try:
            amount = float(amount)
        except (TypeError, ValueError):
            raise ServiceError(
                "Сумма должна быть числом", "invalid_amount"
            ) from None
        if not math.isfinite(amount) or amount <= 0:
            raise ServiceError(
                "Сумма должна быть больше нуля", "invalid_amount"
            )

        snapshot, stale = self._load_rates()
        base_rate = 1.0 if currency == "RUB" else None
        if base_rate is None:
            base_rate, _ = self._find_rate(
                snapshot["pairs"], currency, "RUB"
            )
        if base_rate is None:
            raise ServiceError(
                "Не удалось получить курс к рублю",
                "rates_unavailable",
                503,
            )
        offers = self.catalog.quote(amount, base_rate)
        if verified:
            offers = [offer for offer in offers if offer["verified"]]
        return {
            "currency": currency,
            "amount": amount,
            "base_rate_rub": base_rate,
            "fetched_at": snapshot.get("fetched_at"),
            "stale": stale,
            "source": (
                "cache" if stale else snapshot.get("source_name", "csv")
            ),
            "offers": offers,
        }

    def _load_rates(self):
        cached = self.cache.get_rates()
        if cached and self._fresh(cached.get("fetched_at"), self.rates_ttl):
            return cached, False
        try:
            snapshot = self._fetch_rates()
            return snapshot, False
        except ProviderError as error:
            if cached:
                return cached, True
            raise ServiceError(
                "Нет курсов и нет сохранённых данных",
                "rates_unavailable",
                503,
            ) from error

    def _fetch_rates(self):
        pairs = self.provider.fetch_grouped()
        if not pairs:
            raise ProviderError("no_data")
        snapshot = {
            "fetched_at": as_iso(self.now()),
            "source_name": self.provider_name,
            "pairs": pairs,
        }
        self.cache.save_rates(snapshot)
        return snapshot

    def _fresh(self, fetched_at, ttl):
        if not fetched_at:
            return False
        try:
            moment = datetime.fromisoformat(fetched_at.replace("Z", "+00:00"))
        except ValueError:
            return False
        return (self.now() - moment).total_seconds() < ttl

    @staticmethod
    def _find_rate(pairs, source, target):
        graph = RateService._build_graph(pairs)
        queue = [(source, 1.0, [source])]
        visited = {source}
        while queue:
            current, rate, path = queue.pop(0)
            for code, edge in graph.get(current, {}).items():
                if code in visited:
                    continue
                next_rate = rate * edge
                next_path = path + [code]
                if code == target:
                    return next_rate, next_path
                visited.add(code)
                queue.append((code, next_rate, next_path))
        return None, None

    @staticmethod
    def _build_graph(pairs):
        graph = {}
        for pair, data in pairs.items():
            rate = data.get("rate")
            if not rate:
                continue
            base, quote = pair[:3], pair[3:6]
            graph.setdefault(base, {})[quote] = rate
            graph.setdefault(quote, {})[base] = 1 / rate
        return graph
