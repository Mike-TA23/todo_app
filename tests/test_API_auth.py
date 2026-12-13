from datetime import timedelta

import pytest

from app.models import UserModel
from app.routers import auth


@pytest.fixture
def credentials():
    return {"username": "test-user", "password": "local-test-password"}


@pytest.fixture
def registered_user(client, credentials):
    response = client.post("/users/signUp", json=credentials)
    assert response.status_code == 201
    return response.json()


def test_signup_stores_password_hash_and_returns_public_fields(
    registered_user, credentials, db_session
):
    stored_user = db_session.get(UserModel, registered_user["id"])

    assert stored_user is not None
    assert stored_user.username == credentials["username"]
    assert registered_user == {"id": stored_user.id, "username": stored_user.username}
    assert stored_user.password != credentials["password"]
    assert auth.password_hash.verify(credentials["password"], stored_user.password)


def test_duplicate_signup_preserves_original_login(client, credentials, registered_user):
    second_signup = {**credentials, "password": "different-test-password"}
    response = client.post("/users/signUp", json=second_signup)

    assert response.status_code == 409
    assert response.json()["detail"] == "Username already taken"
    assert client.post("/users/token", data=credentials).status_code == 201
    assert client.post("/users/token", data=second_signup).status_code == 401


@pytest.mark.parametrize("missing_field", ["username", "password"])
def test_signup_requires_credentials(client, credentials, missing_field):
    del credentials[missing_field]
    response = client.post("/users/signUp", json=credentials)

    assert response.status_code == 422
    assert any(
        error["loc"] == ["body", missing_field]
        for error in response.json()["detail"]
    )


def test_login_token_identifies_registered_user(client, credentials, registered_user):
    login = client.post("/users/token", data=credentials)
    assert login.status_code == 201

    token = login.json()
    assert token["token_type"] == "bearer"

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json() == registered_user


@pytest.mark.parametrize("invalid_field", ["username", "password"])
def test_login_rejects_invalid_credentials(
    client, credentials, registered_user, invalid_field
):
    credentials[invalid_field] = "incorrect"
    response = client.post("/users/token", data=credentials)

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer invalid-token"}],
    ids=["missing-token", "malformed-token"],
)
def test_me_requires_bearer_token(client, headers):
    response = client.get("/users/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_expired_token(client, registered_user):
    token = auth.create_access_token(
        {"sub": registered_user["username"]},
        timedelta(minutes=-1),
    )
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_token_for_missing_user(client):
    token = auth.create_access_token({"sub": "absent-user"})
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"