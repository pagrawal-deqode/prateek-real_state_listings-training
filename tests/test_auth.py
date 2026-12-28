from app.common.enums import UserStatus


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
    assert response.json()["status"] == "ACTIVE"
    assert response.json()["role"] == "Buyer/Tenant"


def test_register_owner_success(client, role_factory):
    role_factory("Owner")

    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Amit",
            "last_name": "Verma",
            "email": "amit@example.com",
            "phone": "9876543211",
            "password": "Password123",
            "role": "Owner"
        }
    )

    assert response.status_code == 201
    assert response.json()["status"] == "ACTIVE"


def test_register_agent_pending(client, role_factory):
    role_factory("Agent")

    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Raj",
            "last_name": "Patel",
            "email": "raj@example.com",
            "phone": "9876543212",
            "password": "Password123",
            "role": "Agent"
        }
    )

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"


def test_register_invalid_role(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": "invalid@example.com",
            "phone": "9876543213",
            "password": "Password123",
            "role": "Admin"
        }
    )

    assert response.status_code == 400


def test_register_duplicate_email(client, role_factory):
    role_factory("Buyer/Tenant")

    payload = {
        "first_name": "Rahul",
        "last_name": "Sharma",
        "email": "duplicate@example.com",
        "phone": "9876543214",
        "password": "Password123",
        "role": "Buyer/Tenant"
    }

    assert client.post(
        "/api/v1/auth/register", json=payload
    ).status_code == 201

    payload["phone"] = "9876543215"

    response = client.post(
        "/api/v1/auth/register", json=payload
    )

    assert response.status_code == 409


def test_register_duplicate_phone(client, role_factory):
    role_factory("Buyer/Tenant")

    payload = {
        "first_name": "Rahul",
        "last_name": "Sharma",
        "email": "first@example.com",
        "phone": "9876543216",
        "password": "Password123",
        "role": "Buyer/Tenant"
    }

    assert client.post(
        "/api/v1/auth/register", json=payload
    ).status_code == 201

    payload["email"] = "second@example.com"

    response = client.post(
        "/api/v1/auth/register", json=payload
    )

    assert response.status_code == 409


def test_login_success(client, user_factory):
    user_factory(
        email="login@example.com",
        phone="9876543217"
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "login@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["refresh_token"]


def test_login_wrong_password(client, user_factory):
    user_factory(
        email="wrong@example.com",
        phone="9876543218"
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "wrong@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_login_nonexistent_user(client):
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "missing@example.com",
            "password": "Password123"
        }
    )

    assert response.status_code == 401


def test_login_pending_agent(client, user_factory):
    user_factory(
        role="Agent",
        email="pending@example.com",
        phone="9876543219",
        status=UserStatus.PENDING
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "pending@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403


def test_login_suspended_user(client, user_factory):
    user_factory(
        email="suspended@example.com",
        phone="9876543220",
        status=UserStatus.SUSPENDED
    )

    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": "suspended@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 403


def test_refresh_token_rotation(
    client,
    user_factory
):
    user_factory(
        email="refresh@example.com",
        phone="9876543221"
    )

    login = client.post(
        "/api/v1/auth/login",
        data={
            "username": "refresh@example.com",
            "password": "TestPassword123"
        }
    )

    old_refresh = login.json()["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh-token",
        json={"refresh_token": old_refresh}
    )

    assert response.status_code == 200

    new_refresh = response.json()["refresh_token"]
    assert new_refresh != old_refresh

    reuse = client.post(
        "/api/v1/auth/refresh-token",
        json={"refresh_token": old_refresh}
    )

    assert reuse.status_code == 401


def test_refresh_rejects_access_token(
    client,
    user_factory,
    token_pair_factory
):
    user = user_factory()
    tokens = token_pair_factory(user)

    response = client.post(
        "/api/v1/auth/refresh-token",
        json={"refresh_token": tokens["access_token"]}
    )

    assert response.status_code == 401


def test_logout_success(
    client,
    user_factory,
    token_pair_factory
):
    user = user_factory()
    tokens = token_pair_factory(user)

    response = client.post(
        "/api/v1/auth/logout",
        headers={
            "Authorization": f"Bearer {tokens['access_token']}"
        },
        json={"refresh_token": tokens["refresh_token"]}
    )

    assert response.status_code == 200

    # The access token should no longer authenticate requests.
    profile = client.get(
        "/api/v1/users/get-my-profile",
        headers={
            "Authorization": f"Bearer {tokens['access_token']}"
        }
    )

    assert profile.status_code == 401