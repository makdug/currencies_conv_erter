"""Небольшой пример запуска логики без HTTP-сервера."""

from dotenv import load_dotenv

from currency.factory import create_service

load_dotenv()


def main():
    service = create_service()
    result = service.get_services("EUR", 25)
    print("База:", result["currency"], "-> RUB:", result["base_rate_rub"])
    for offer in result["offers"]:
        print(offer["name"], "—", offer["total_rub"], "₽")
    print("Сервисов в каталоге:", len(service.catalog.services))


if __name__ == "__main__":
    main()
