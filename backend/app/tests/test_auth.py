def register_user(client, email="purvi_test@example.com"):
    return client.post(
        "/api/auth/register",
        json={
            "name": "Purvi Test",
            "email": email,
            "password": "Test@12345"
        }
    )


def login_user(client, email="purvi_test@example.com"):
    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "Test@12345"
        }
    )
    return response.json()["access_token"]


def test_register_user(client):
    response = register_user(client)

    assert response.status_code == 201
    assert response.json()["email"] == "purvi_test@example.com"


def test_duplicate_email_registration(client):
    register_user(client)

    response = register_user(client)

    assert response.status_code == 409


def test_login_user(client):
    register_user(client)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "purvi_test@example.com",
            "password": "Test@12345"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_invalid_login(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "wrong@example.com",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_get_current_user(client):
    register_user(client)
    token = login_user(client)

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == "purvi_test@example.com"


def test_current_user_without_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code in (401, 403)

def test_login_with_wrong_password(client):
    register_user(client)

    response = client.post(
        "/api/auth/login",
        json={
            "email": "purvi_test@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_register_with_invalid_email(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "invalid-email",
            "password": "Test@12345"
        }
    )

    assert response.status_code == 422


def test_register_with_short_password(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "shortpass@example.com",
            "password": "123"
        }
    )

    assert response.status_code == 422


def test_invalid_jwt_token(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"}
    )

    assert response.status_code == 401


def test_staff_cannot_access_admin_check(client):
    register_user(client)
    token = login_user(client)

    response = client.get(
        "/api/auth/admin-check",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_registration_cannot_assign_admin_role(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "role_test@example.com",
            "password": "Test@12345",
            "role": "admin"
        }
    )

    assert response.status_code == 201
    assert response.json()["role"] == "staff"
