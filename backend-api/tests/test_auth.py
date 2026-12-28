async def test_registration_login_and_refresh(sandbox):
    client, _ = sandbox
    body = {"email": "buyer@example.org", "password": "test-password"}
    response = await client.post("auth/register", json=body)
    assert response.status_code == 200
    assert response.json()["email"] == body["email"]
    assert "password_hash" not in response.json()
    assert (await client.post("auth/register", json=body)).status_code == 400
    assert (await client.post("auth/login", json=body | {"password": "wrong"})).status_code == 401
    token = (await client.post("auth/login", json=body)).json()["access_token"]
    refreshed = await client.post("auth/refresh", headers={"Authorization": f"Bearer {token}"})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]
