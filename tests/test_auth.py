def test_register_buyer_success(client, role_factory):
    role_factory("Buyer/Tenant")

    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Rahul",
            "last_name": "Sharma",
            "email": "rahul@example.com",
            "phone": "9876543210",
            "password": "Password123",
            "role": "Buyer/Tenant"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "rahul@example.com"
    assert data["role"] == "Buyer/Tenant"
    assert data["status"] == "ACTIVE"
    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_email(client, role_factory):
    role_factory("Buyer/Tenant")

    payload = {
        "first_name": "Rahul",
        "last_name": "Sharma",
        "email": "duplicate@example.com",
        "phone": "9876543210",
        "password": "Password123",
        "role": "Buyer/Tenant"
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=payload
    )

    assert first_response.status_code == 201

    payload["phone"] = "9876543211"

    second_response = client.post(
        "/api/v1/auth/register",
        json=payload
    )

    assert second_response.status_code == 409
    assert second_response.json()["detail"] == (
        "Email is already registered"
    )


def test_login_success(client, user_factory):
    user_factory(
        role="Buyer/Tenant",
        email="login@example.com",
        phone="9876543210"
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "login@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]


def test_login_wrong_password(client, user_factory):
    user_factory(
        role="Buyer/Tenant",
        email="login@example.com",
        phone="9876543210"
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "login@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Incorrect email or password"
    )


def test_login_inactive_agent(client, user_factory):
    from app.common.enums import UserStatus

    user_factory(
        role="Agent",
        email="pending-agent@example.com",
        phone="9876543211",
        status=UserStatus.PENDING
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "pending-agent@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Your account is not active"
    )


def test_invalid_access_token_rejected(client):
    response = client.get(
        "/api/v1/users/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401


def test_refresh_token_rotation(
    client,
    user_factory
):
    user_factory(
        role="Buyer/Tenant",
        email="refresh@example.com",
        phone="9876543210"
    )

    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "refresh@example.com",
            "password": "TestPassword123"
        }
    )

    assert login_response.status_code == 200

    old_refresh_token = login_response.json()["refresh_token"]

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": old_refresh_token
        }
    )

    assert refresh_response.status_code == 200

    new_tokens = refresh_response.json()

    assert new_tokens["access_token"]
    assert new_tokens["refresh_token"]
    assert new_tokens["refresh_token"] != old_refresh_token

    # The old refresh token has been revoked.
    reuse_response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": old_refresh_token
        }
    )

    assert reuse_response.status_code == 401

