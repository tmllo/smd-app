"""Tests of the API: real HTTP requests to the app, on an in-memory database."""

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from ledger import api, storage
from ledger.db import Account


@pytest.fixture
def client(session):
    session.add_all([Account(name="checking"), Account(name="savings")])
    session.commit()
    storage.add_transaction(
        session, "checking", Decimal("-10.00"), "food", "Lunch", date(2026, 3, 1)
    )
    storage.add_transaction(
        session, "savings", Decimal("50.00"), "interest", "Interest", date(2026, 3, 2)
    )

    def get_test_session():
        yield session

    api.app.dependency_overrides[api.get_session] = get_test_session
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


NEW = {
    "account": "checking",
    "date": "2026-03-05",
    "description": "Coffee",
    "category": "food",
    "amount": "-2.50",
}


def test_list_accounts(client):
    response = client.get("/api/accounts")
    assert response.status_code == 200
    assert response.json() == [
        {"name": "checking", "balance": "-10.00"},
        {"name": "savings", "balance": "50.00"},
    ]


def test_get_a_transaction(client):
    response = client.get("/api/transactions/1")
    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "account": "checking",
        "date": "2026-03-01",
        "description": "Lunch",
        "category": "food",
        "amount": "-10.00",
    }


def test_a_missing_transaction_is_a_404(client):
    assert client.get("/api/transactions/99").status_code == 404


def test_filter_transactions_by_category(client):
    response = client.get("/api/transactions", params={"category": "interest"})
    assert response.status_code == 200
    assert [t["description"] for t in response.json()] == ["Interest"]


def test_create_a_transaction(client):
    response = client.post("/api/transactions", json=NEW)
    assert response.status_code == 201
    assert response.json()["id"] == 3
    assert client.get("/api/transactions/3").json()["description"] == "Coffee"


def test_an_unknown_account_is_a_400(client):
    response = client.post("/api/transactions", json={**NEW, "account": "nowhere"})
    assert response.status_code == 400
    assert "nowhere" in response.json()["detail"]


def test_an_invalid_date_is_a_422(client):
    response = client.post("/api/transactions", json={**NEW, "date": "tomorrow"})
    assert response.status_code == 422


def test_delete_a_transaction(client):
    assert client.delete("/api/transactions/1").status_code == 204
    assert client.get("/api/transactions/1").status_code == 404


FRONTEND = "http://localhost:5500"


def test_cors_allows_the_frontend(client):
    response = client.get("/api/accounts", headers={"Origin": FRONTEND})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONTEND


def test_cors_ignores_other_origins(client):
    response = client.get("/api/accounts", headers={"Origin": "https://example.com"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_cors_preflight_of_a_post(client):
    response = client.options(
        "/api/transactions",
        headers={
            "Origin": FRONTEND,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONTEND
    assert "POST" in response.headers["access-control-allow-methods"]
