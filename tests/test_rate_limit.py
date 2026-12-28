def test_login_rate_limit(client):
    responses = []

    for _ in range(6):
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "unknown@example.com",
                "password": "WrongPassword123"
            }
        )

        responses.append(response.status_code)

    assert responses[:5] == [401, 401, 401, 401, 401]
    assert responses[5] == 429