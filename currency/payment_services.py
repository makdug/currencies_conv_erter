"""Каталог сервисов оплаты: загрузка и расчёт итоговой цены."""

import json
from pathlib import Path


class PaymentServicesError(Exception):
    """Ошибка каталога сервисов оплаты."""


class PaymentServicesCatalog:
    """Список сервисов оплаты и расчёт итоговых цен в рублях."""

    def __init__(self, path):
        self.path = Path(path)
        self.services = self._load()

    def _load(self):
        try:
            with self.path.open(encoding="utf-8") as file:
                rows = json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise PaymentServicesError("catalog_unavailable") from error
        if not isinstance(rows, list):
            raise PaymentServicesError("catalog_invalid")
        services = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            service = self._parse(row)
            if service is not None:
                services.append(service)
        return services

    @staticmethod
    def _parse(row):
        try:
            service = {
                "id": str(row["id"]),
                "name": str(row["name"]),
                "url": str(row.get("url", "")),
                "markup_pct": float(row.get("markup_pct", 0)),
                "fee_pct": float(row.get("fee_pct", 0)),
                "fee_fixed_rub": float(row.get("fee_fixed_rub", 0)),
                "min_rub": float(row.get("min_rub", 0)),
                "avg_minutes": int(row.get("avg_minutes", 0)),
                "rating": (
                    None
                    if row.get("rating") is None
                    else float(row["rating"])
                ),
                "reviews": int(row.get("reviews", 0)),
                "verified": bool(row.get("verified", False)),
                "checked_at": str(row.get("checked_at", "")),
                "notes": str(row.get("notes", "")),
            }
        except (KeyError, TypeError, ValueError):
            return None
        if not service["id"] or not service["name"]:
            return None
        return service

    def quote(self, amount, base_rate_rub):
        """Считает итоговую цену по каждому сервису и сортирует по выгоде."""
        base_rub = amount * base_rate_rub
        offers = []
        for service in self.services:
            if base_rub < service["min_rub"]:
                continue
            rate = base_rate_rub * (1 + service["markup_pct"] / 100)
            cost = amount * rate
            fee = cost * service["fee_pct"] / 100 + service["fee_fixed_rub"]
            offers.append(
                {
                    "id": service["id"],
                    "name": service["name"],
                    "url": service["url"],
                    "markup_pct": service["markup_pct"],
                    "fee_pct": service["fee_pct"],
                    "rate_rub": round(rate, 4),
                    "cost_rub": round(cost, 2),
                    "fee_rub": round(fee, 2),
                    "total_rub": round(cost + fee, 2),
                    "rating": service["rating"],
                    "reviews": service["reviews"],
                    "avg_minutes": service["avg_minutes"],
                    "verified": service["verified"],
                    "checked_at": service["checked_at"],
                    "notes": service["notes"],
                }
            )
        offers.sort(
            key=lambda offer: (offer["total_rub"], -(offer["rating"] or 0))
        )
        if not offers:
            return offers
        best = offers[0]["total_rub"]
        for offer in offers:
            offer["diff_best_rub"] = round(offer["total_rub"] - best, 2)
            offer["diff_best_pct"] = round(
                (offer["total_rub"] / best - 1) * 100, 1
            )
        return offers
