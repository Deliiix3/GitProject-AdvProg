import pytest
from fastapi.testclient import TestClient

from app import auth, users_db
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = str(tmp_path / "test_users.db")
    monkeypatch.setattr(users_db, "DB_PATH", test_db)
    users_db.init_db()
    users_db.create_user("admin", auth.hash_password("admin123"), ["ROLE_ADMIN"])
    users_db.create_user("regular", auth.hash_password("user123"), ["ROLE_USER"])
    with TestClient(app) as test_client:
        yield test_client


def _get_token(client: TestClient, username: str, password: str) -> str:
    res = client.post("/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_login_success_and_failure(client):
    ok = client.post("/login", json={"username": "admin", "password": "admin123"})
    assert ok.status_code == 200
    assert "access_token" in ok.json()
    assert ok.json()["token_type"] == "bearer"

    wrong_pw = client.post("/login", json={"username": "admin", "password": "bad"})
    assert wrong_pw.status_code == 401

    no_user = client.post("/login", json={"username": "ghost", "password": "123"})
    assert no_user.status_code == 401


def test_create_user_with_and_without_admin_role(client):
    admin_token = _get_token(client, "admin", "admin123")
    res = client.post(
        "/users",
        json={"username": "newuser", "password": "secret", "roles": ["ROLE_USER"]},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 201
    assert res.json()["username"] == "newuser"

    user_token = _get_token(client, "regular", "user123")
    forbidden = client.post(
        "/users",
        json={"username": "blocked", "password": "secret", "roles": ["ROLE_USER"]},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert forbidden.status_code == 403


def test_user_details_authorized_and_missing_token(client):
    no_token = client.get("/user_details")
    assert no_token.status_code in (401, 403)

    token = _get_token(client, "admin", "admin123")
    res = client.get("/user_details", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["sub"] == "admin"
    assert "ROLE_ADMIN" in res.json()["roles"]


def test_protected_endpoints_require_token(client):
    assert client.get("/movies").status_code in (401, 403)
    token = _get_token(client, "regular", "user123")
    res = client.get("/movies?limit=2", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert len(res.json()) == 2
