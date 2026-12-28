import pytest


@pytest.mark.parametrize("method,path", [
    ("POST", "forecast/run?territory_id=1"), ("GET", "forecast/list"),
    ("GET", "forecast/1"), ("DELETE", "forecast/1"), ("GET", "offers"),
    ("POST", "offers"), ("DELETE", "offers/1"), ("GET", "auth/me")
])
async def test_protected_routes(sandbox, method, path):
    client, _ = sandbox
    assert (await client.request(method, path)).status_code in (401, 403)
    response = await client.request(method, path, headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401
