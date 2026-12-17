# pay dash

[![CI](https://github.com/makdug/currencies_conv_erter/actions/workflows/ci.yml/badge.svg)](https://github.com/makdug/currencies_conv_erter/actions/workflows/ci.yml)

Учебный дашборд сервисов оплаты зарубежных сервисов: показывает итоговую цену
в рублях с учётом курса и комиссии, сортирует сервисы по выгоде и помогает
выбрать надёжный.

## Что умеет

- Считает итоговую цену по каждому сервису: курс валюты + наценка сервиса
  + комиссия.
- Сортирует сервисы от дешёвого к дорогому, показывает «лучший» и «дороже
  на N ₽».
- Раскрывает разбор цены: курс, наценка, стоимость, комиссия, итого.
- Показывает надёжность: рейтинг, отзывы, «проверен вручную», дату проверки.
- Фильтр «только проверенные», сумма и валюта на выбор (127 валют).
- Переключает язык RU/EN, обновляет данные раз в минуту.
- Работает с CSV-курсами, JSON-кэшем и MongoDB.

## Откуда данные

Курсы валют лежат в `currency/rates.csv` — это снимок USD-пар, обновляется
вручную. Курс нужной валюты к рублю ищется по графу валют: например,
`EUR → USD → RUB`.

Сервисы оплаты описаны в `currency/payment_services.json`: наценка к курсу,
комиссия, минимальная сумма, среднее время зачисления, рейтинг, отзывы,
признак «проверен вручную», дата проверки. Названия сервисов вымышленные —
это пример для учебного проекта.

## Как считается итоговая цена

1. Сумма пересчитывается в рубли по курсу валюты к рублю.
2. `курс сервиса = курс к рублю × (1 + markup_pct / 100)`
3. `стоимость = сумма × курс сервиса`
4. `комиссия = стоимость × fee_pct / 100 + fee_fixed_rub`
5. `итого = стоимость + комиссия`

Сервисы, у которых базовая сумма в рублях меньше `min_rub`, в выдачу
не попадают. У каждой цены есть дата проверки `checked_at` — данные
о сервисах обновляются вручную.

## Быстрый старт

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
python server.py
```

Откройте <http://localhost:8008>.

### Docker

```bash
cp .env.example .env
docker compose up --build
```

В `docker-compose.yml` поднимаются приложение и MongoDB. Если MongoDB не нужна,
уберите `MONGO_URL` из окружения приложения.

### Логика без HTTP

`main.py` показывает работу классов без серверной обвязки:

```bash
python main.py
```

В PyCharm этот файл можно запустить через **Run** или **Debug**. Точки останова
удобно ставить в `currency/service.py` и `currency/payment_services.py`.

## MongoDB

По умолчанию кэш курсов хранится в JSON-файле. Чтобы включить MongoDB, задайте:

```bash
MONGO_URL=mongodb://localhost:27017
MONGO_DB=pay_dash
```

В тестах MongoDB подменяется через `mongomock`, поэтому настоящая база для
прогона тестов не нужна.

## Переменные окружения

| Переменная | По умолчанию | Зачем нужна |
| --- | --- | --- |
| `CSV_RATES_PATH` | `currency/rates.csv` | Локальный CSV с курсами. |
| `PAYMENT_SERVICES_PATH` | `currency/payment_services.json` | Каталог сервисов оплаты. |
| `HOST` | `127.0.0.1` | Адрес сервера. |
| `PORT` | `8008` | Порт сервера. |
| `CACHE_PATH` | `data/cache.json` | JSON-хранилище, если MongoDB выключена. |
| `MONGO_URL` | — | Строка подключения к MongoDB. |
| `MONGO_DB` | `pay_dash` | Имя базы MongoDB. |
| `RATES_TTL` | `60` | Сколько секунд считать снимок курсов свежим. |
| `FLASK_DEBUG` | `0` | `1` включает режим отладки Flask. |

## API

| Метод | Адрес | Что делает |
| --- | --- | --- |
| `GET` | `/` | Dashboard. |
| `GET` | `/api/currencies` | Список валют. |
| `GET` | `/api/services?amount=25&currency=EUR` | Сервисы и итоговая цена. |
| `GET` | `/api/services?amount=25&currency=EUR&verified=1` | Только проверенные. |
| `GET` | `/api/health` | Состояние сервиса и хранилища. |

Примеры запросов:

```bash
curl "http://localhost:8008/api/services?amount=25&currency=EUR"
curl "http://localhost:8008/api/services?amount=25&currency=EUR&verified=1"
curl "http://localhost:8008/api/health"
```

Пример ответа `/api/services` (сокращено):

```json
{
  "currency": "EUR",
  "amount": 25.0,
  "base_rate_rub": 89.3716,
  "fetched_at": "2026-12-17T21:45:27.655928Z",
  "stale": false,
  "source": "csv",
  "offers": [
    {
      "id": "xpay",
      "name": "XPay",
      "url": "https://example.com/xpay",
      "markup_pct": 1.8,
      "fee_pct": 3.0,
      "rate_rub": 90.9803,
      "cost_rub": 2274.51,
      "fee_rub": 68.24,
      "total_rub": 2342.74,
      "rating": 4.6,
      "reviews": 87,
      "avg_minutes": 5,
      "verified": true,
      "checked_at": "2026-12-16",
      "notes": "карта РФ, возврат при сбое",
      "diff_best_rub": 0.0,
      "diff_best_pct": 0.0
    }
  ]
}
```

Пример ответа `/api/health`:

```json
{
  "status": "ok",
  "provider": "csv",
  "cache": {
    "has_rates": true,
    "path": "data/cache.json",
    "backend": "json"
  }
}
```

Готовая коллекция Postman лежит в `postman/pay_dash.postman_collection.json`.

## Результаты и тестирование

- 3 API-эндпоинта и dashboard.
- 53 автотеста.
- 100% покрытия логики по бранчам.
- Проверяются расчёт итоговой цены, сортировка, фильтры, каталог сервисов,
  CSV-источник, негативные сценарии, MongoDB через `mongomock` и HTTP-запросы
  к `http://localhost:8008`.
- CI запускает `flake8` и `pytest --cov`.

## Проверки

```bash
pytest --cov
flake8 .
```

`pytest` проверяет логику, API, CSV-провайдер, JSON- и MongoDB-хранилища.
Внешних API у проекта нет: курсы берутся из локального CSV.
`flake8` проверяет соблюдение PEP 8.

## Планы

- [ ] Обновлять курсы и условия сервисов по расписанию.
- [ ] Отзывы пользователей и сравнение двух сервисов рядом.
- [ ] История цен.
- [ ] Добавить service worker и PWA, чтобы dashboard открывался без сети.

## Структура проекта

```text
currency/
  cache.py              # JSON-кэш курсов и MongoDB-хранилище
  catalog.py            # загрузка списка валют
  csv_provider.py       # провайдер курсов из CSV
  currencies.json       # 127 валют: код, название, символ
  errors.py             # ProviderError
  factory.py            # сборка сервиса по переменным окружения
  payment_services.json # каталог сервисов оплаты
  payment_services.py   # расчёт итоговой цены и сортировка
  rates.csv             # снимок курсов (USD-пары)
  service.py            # курсы, кэш, выдача сервисов
templates/
  index.html            # dashboard
static/
  app.js                # логика интерфейса
  styles.css            # стили
tests/                  # pytest, coverage и requests-тесты
server.py               # Flask-приложение и API
main.py                 # пример запуска без HTTP
```

## Ограничения

- Курсы — снимок CSV: сами не обновляются, для автообновления нужен
  отдельный скрипт или планировщик.
- Сервисы, комиссии и отзывы — пример (названия вымышленные),
  обновляются вручную.
- Модель комиссии упрощена: процент + фиксированная сумма.
- Цена — оценка, а не оферта: факт может отличаться на пару рублей.
- Проект учебный и не является инвестиционной рекомендацией.
