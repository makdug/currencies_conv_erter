import json
import os
import tempfile
import threading
from pathlib import Path

from pymongo import MongoClient


class JsonCache:
    """Локальный JSON-кэш курсов."""

    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self.data = self._read()

    def _read(self):
        try:
            with self.path.open(encoding="utf-8") as file:
                return json.load(file)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _write(self):
        """Пишем через временный файл, чтобы не оставить битый JSON."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            dir=self.path.parent,
            suffix=".tmp",
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as file:
                json.dump(self.data, file, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def get_rates(self):
        with self._lock:
            return self.data.get("rates")

    def save_rates(self, rates):
        with self._lock:
            self.data["rates"] = rates
            self._write()

    def info(self):
        with self._lock:
            rates = self.data.get("rates") or {}
            return {
                "has_rates": bool(rates),
                "path": str(self.path),
                "backend": "json",
            }


class MongoCache:
    """Хранилище в MongoDB с тем же интерфейсом, что и JsonCache."""

    def __init__(
        self,
        url="mongodb://localhost:27017",
        db_name="pay_dash",
        client=None,
    ):
        self.url = url
        self.db_name = db_name
        self.client = client or MongoClient(url)
        self.db = self.client[db_name]
        self._rates = self.db["rates"]

    @staticmethod
    def _get(collection, key):
        document = collection.find_one({"_id": key})
        return document.get("data") if document else None

    @staticmethod
    def _set(collection, key, data):
        collection.replace_one(
            {"_id": key},
            {"_id": key, "data": data},
            upsert=True,
        )

    def get_rates(self):
        return self._get(self._rates, "rates")

    def save_rates(self, rates):
        self._set(self._rates, "rates", rates)

    def info(self):
        rates = self.get_rates()
        return {
            "has_rates": bool(rates),
            "path": self.url,
            "backend": "mongodb",
        }
