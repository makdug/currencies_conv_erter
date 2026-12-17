import os
import socket
import threading
import time

import pytest
import requests
from werkzeug.serving import make_server

BASE_URL = "http://127.0.0.1:8008"


def _port_is_open():
    with socket.socket() as sock:
        sock.settimeout(0.2)
        return sock.connect_ex(("127.0.0.1", 8008)) == 0


@pytest.fixture(scope="session", autouse=True)
def live_server(tmp_path_factory):
    if _port_is_open():
        yield BASE_URL
        return

    os.environ["MONGO_URL"] = ""
    os.environ["CACHE_PATH"] = str(
        tmp_path_factory.mktemp("live") / "cache.json"
    )
    os.environ["CSV_RATES_PATH"] = "currency/rates.csv"
    os.environ["PAYMENT_SERVICES_PATH"] = "currency/payment_services.json"

    from server import create_app

    app = create_app()
    server = make_server("127.0.0.1", 8008, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    for _ in range(50):
        try:
            requests.get(f"{BASE_URL}/api/health", timeout=0.2)
            break
        except requests.RequestException:
            time.sleep(0.1)

    yield BASE_URL

    server.shutdown()
    thread.join(timeout=2)


def test_health(live_server):
    response = requests.get(f"{live_server}/api/health", timeout=5)
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_services(live_server):
    response = requests.get(
        f"{live_server}/api/services",
        params={"amount": 25, "currency": "EUR"},
        timeout=5,
    )
    payload = response.json()
    assert response.status_code == 200
    assert payload["currency"] == "EUR"
    assert payload["offers"]
    assert payload["offers"][0]["id"] == "xpay"


def test_services_verified(live_server):
    response = requests.get(
        f"{live_server}/api/services",
        params={"amount": 25, "currency": "EUR", "verified": 1},
        timeout=5,
    )
    payload = response.json()
    assert response.status_code == 200
    assert all(offer["verified"] for offer in payload["offers"])


def test_negative_amount(live_server):
    response = requests.get(
        f"{live_server}/api/services",
        params={"amount": -1, "currency": "EUR"},
        timeout=5,
    )
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_amount"
