import csv
from pathlib import Path

from .errors import ProviderError


class CsvRateProvider:
    """Провайдер курсов из локального CSV-файла.

    Формат файла: base,quote,rate. Данные — снимок курсов, обновляется вручную.
    """

    source_name = "csv"

    def __init__(self, path):
        self.path = Path(path)
        self.pairs = self._load()

    def _load(self):
        try:
            with self.path.open(encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                pairs = {}
                for row in reader:
                    base = (row.get("base") or "").strip().upper()
                    quote = (row.get("quote") or "").strip().upper()
                    rate = float(row.get("rate") or 0)
                    if not base or not quote or rate <= 0:
                        continue
                    pairs[f"{base}{quote}"] = {"rate": rate}
                return pairs
        except FileNotFoundError as error:
            raise ProviderError("csv_not_found") from error
        except (KeyError, TypeError, ValueError) as error:
            raise ProviderError("csv_invalid") from error

    def fetch_grouped(self, day=None):
        return self.pairs
