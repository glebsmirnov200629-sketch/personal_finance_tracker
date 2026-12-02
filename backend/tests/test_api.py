import os
from decimal import Decimal
 
# Устанавливаем тестовый URL ДО импорта приложения.
os.environ["DATABASE_URL"] = "sqlite+pysqlite://"
 
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
 
from app.db import Base, get_db
from app.main import app
 
engine = create_engine(
    "sqlite+pysqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine)
 
 
@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
 
    def override_get_db():
        with TestingSession() as session:
            yield session
 
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
 
 
def account(client, name, opening_balance="0.00"):
    response = client.post(
        "/api/v1/accounts",
        json={"name": name, "kind": "card", "opening_balance": opening_balance},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]
 
 
def category(client, name, kind):
    response = client.post(
        "/api/v1/categories", json={"name": name, "kind": kind}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]
 
 
def add_transaction(client, **kwargs):
    response = client.post(
        "/api/v1/transactions",
        json={"amount": "100.00", "operation_date": "2026-12-01", **kwargs},
    )
    return response
 
 
def test_finance_scenario(client):
    card = account(client, "Карта", "10000.00")
    deposit = account(client, "Вклад")
    salary = category(client, "Зарплата", "income")
    food = category(client, "Продукты", "expense")
 
    assert add_transaction(
        client, kind="income", to_account_id=card,
        category_id=salary, amount="50000.00"
    ).status_code == 201
    assert add_transaction(
        client, kind="expense", from_account_id=card,
        category_id=food, amount="4000.00"
    ).status_code == 201
    assert add_transaction(
        client, kind="transfer", from_account_id=card,
        to_account_id=deposit, amount="15000.00"
    ).status_code == 201
 
    accounts = {x["name"]: x for x in client.get("/api/v1/accounts").json()}
    summary = client.get("/api/v1/summary").json()
    assert Decimal(accounts["Карта"]["balance"]) == Decimal("41000.00")
    assert Decimal(accounts["Вклад"]["balance"]) == Decimal("15000.00")
    assert Decimal(summary["income"]) == Decimal("50000.00")
    assert Decimal(summary["expense"]) == Decimal("4000.00")
    assert Decimal(summary["total_balance"]) == Decimal("56000.00")
 
 
def test_invalid_transaction_is_rejected(client):
    card = account(client, "Карта")
    food = category(client, "Продукты", "expense")
    response = add_transaction(
        client, kind="income", to_account_id=card, category_id=food
    )
    assert response.status_code == 400
    assert client.get("/api/v1/transactions").json() == []
 
 
def test_transfer_to_same_account_is_rejected(client):
    card = account(client, "Карта")
    response = add_transaction(
        client, kind="transfer", from_account_id=card, to_account_id=card
    )
    assert response.status_code == 400
 
 
def test_delete_recalculates_balance(client):
    card = account(client, "Карта", "100.00")
    salary = category(client, "Зарплата", "income")
    res = add_transaction(client, kind="income", to_account_id=card,
                          category_id=salary, amount="20.00")
    assert res.status_code == 201
    transaction_id = res.json()["id"]
    assert client.delete(f"/api/v1/transactions/{transaction_id}").status_code == 204
    assert Decimal(client.get("/api/v1/accounts").json()[0]["balance"]) == Decimal("100.00")
