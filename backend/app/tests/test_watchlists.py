import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.user import User
from app.models.watchlist import Watchlist, WatchlistItem


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [User.__table__, Watchlist.__table__, WatchlistItem.__table__]
    Base.metadata.create_all(engine, tables=tables)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine, tables=list(reversed(tables)))
    engine.dispose()


def _auth_headers(client: TestClient, username: str) -> dict[str, str]:
    client.post(
        "/users/",
        json={"username": username, "email": f"{username}@example.com", "password": "StrongPass123!"},
    )
    resp = client.post("/users/login", data={"username": username, "password": "StrongPass123!"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_watchlist_crud_and_isolation(client: TestClient):
    h1 = _auth_headers(client, "userone")
    h2 = _auth_headers(client, "usertwo")

    create_resp = client.post("/watchlists/", json={"name": "Nifty Leaders"}, headers=h1)
    assert create_resp.status_code == 201
    wl_id = create_resp.json()["id"]

    # Add item
    item_resp = client.post(
        f"/watchlists/{wl_id}/items",
        json={"symbol": "reliance", "exchange": "nse", "notes": "Core holding"},
        headers=h1,
    )
    assert item_resp.status_code == 201
    item_data = item_resp.json()
    assert item_data["symbol"] == "RELIANCE"
    assert item_data["exchange"] == "NSE"

    # Duplicate item rejected
    dup_resp = client.post(
        f"/watchlists/{wl_id}/items",
        json={"symbol": "RELIANCE", "exchange": "NSE"},
        headers=h1,
    )
    assert dup_resp.status_code == 409

    # User 2 cannot access User 1's watchlist
    assert client.get(f"/watchlists/{wl_id}", headers=h2).status_code == 403
    assert client.delete(f"/watchlists/{wl_id}", headers=h2).status_code == 403

    # Remove item and delete watchlist
    assert client.delete(f"/watchlists/{wl_id}/items/{item_data['id']}", headers=h1).status_code == 200
    assert client.delete(f"/watchlists/{wl_id}", headers=h1).status_code == 200
