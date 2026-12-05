import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.portfolio import Portfolio
from app.models.transaction import Transaction
from app.models.user import User
from app.models.watchlist import Watchlist, WatchlistItem


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [
        User.__table__,
        Portfolio.__table__,
        Transaction.__table__,
        Watchlist.__table__,
        WatchlistItem.__table__,
    ]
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


def _register_and_login(client: TestClient, username: str, email: str, password: str = "StrongPass123!") -> tuple[int, str]:
    reg = client.post(
        "/users/",
        json={"username": username, "email": email, "password": password},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]

    login = client.post(
        "/users/login",
        data={"username": username, "password": password},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    return user_id, token


def test_health_endpoint(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_duplicate_user_returns_409(client: TestClient):
    _register_and_login(client, "alice", "alice@example.com")
    dup = client.post(
        "/users/",
        json={"username": "alice", "email": "alice2@example.com", "password": "StrongPass123!"},
    )
    assert dup.status_code == 409


def test_user_isolation_and_auth_guards(client: TestClient):
    alice_id, alice_token = _register_and_login(client, "alice", "alice@example.com")
    bob_id, bob_token = _register_and_login(client, "bob", "bob@example.com")

    # Unauthenticated access to /users/{id} must fail
    unauth = client.get(f"/users/{alice_id}")
    assert unauth.status_code == 401

    # Bob cannot read Alice's profile
    forbidden = client.get(
        f"/users/{alice_id}",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert forbidden.status_code == 403

    # GET /users/ only returns current user
    list_resp = client.get(
        "/users/",
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert list_resp.status_code == 200
    users = list_resp.json()
    assert len(users) == 1
    assert users[0]["username"] == "alice"

    # /users/me works
    me_resp = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == bob_id
