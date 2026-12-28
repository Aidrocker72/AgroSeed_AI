from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from database.models import Company, Forecast, Territory, User
from owner import provision
from renew import renew

URL = "admin/companies"
OWNER = "boss@example.org"
PASSWORD = "example-test-password"
QUOTE = dict(product="Private product", supplier="Private supplier", offered_on="2026-03-01",
             price_rub="1250.50", weight_kg="25.000")


async def login(client):
    result = await client.post("auth/login", json={"email": OWNER, "password": PASSWORD})
    assert result.json()["is_admin"]
    return {"Authorization": f"Bearer {result.json()['access_token']}"}


@pytest.fixture
async def admin(sandbox):
    client, sessions = sandbox
    async with sessions() as db:
        await provision(db, OWNER, PASSWORD)
    return await login(client)


async def test_public_registration_cannot_create_admin(sandbox):
    client, sessions = sandbox
    data = {"email": "buyer@example.org", "password": PASSWORD, "is_admin": True, "admin_session": "fake"}
    assert (await client.post("auth/register", json=data)).status_code == 200
    user = (await client.post("auth/login", json=data)).json()
    assert not user["is_admin"]
    token = {"Authorization": "Bearer " + user["access_token"]}
    for method, path in [("GET", "admin/history"), ("GET", URL), ("GET", URL + "/1/history"), ("POST", URL + "/1/access")]:
        for headers in ({}, token):
            resp = await client.request(method, path, headers=headers,
                                        json={"action": "renew", "days": 7, "version": 0})
            assert resp.status_code in (401, 403)
    async with sessions() as db:
        for reset in (True, False):
            with pytest.raises(ValueError):
                await provision(db, data["email"], PASSWORD, reset=reset)


async def test_privileged_login_invalidates_older_session(sandbox, admin):
    client, sessions = sandbox
    assert (await client.get(URL, headers=admin)).json()["items"] == []
    new = await login(client)
    assert (await client.get(URL, headers=admin)).status_code == 401
    assert (await client.post("auth/refresh", headers=admin)).status_code == 401
    assert (await client.get(URL + "/1/history", headers=new)).status_code == 404
    assert (await client.post(URL + "/1/access", headers=new, json={"action": "resume", "version": 0})).status_code == 404
    async with sessions() as db:
        await provision(db, OWNER, "reset-test-password", reset=True)
    assert (await client.get(URL, headers=new)).status_code == 401


async def test_company_metrics_filters_and_privacy(sandbox, admin, signup):
    client, sessions = sandbox
    customer = await signup(client, "farm@example.org")
    await signup(client, "second@example.org")
    await client.post("offers", headers=customer, json=QUOTE)
    await client.post("offers", headers=customer, json=QUOTE | {"price_rub": 1500})
    async with sessions() as db:
        user = await db.scalar(select(User).where(User.email == "farm@example.org"))
        db.add(Territory(id=1, name="Test"))
        for _ in range(3):
            db.add(Forecast(user_id=user.id, territory_id=1, raw_data={}, ai_result={"private": "secret"}))
        await db.commit()
    response = await client.get(URL, headers=admin, params={"q": "FARM@"})
    assert response.headers["cache-control"] == "no-store"
    assert not any(word in response.text for word in ["password", "secret", "Private", "admin_session"])
    result = response.json()
    assert result["total"] == 1 and result["summary"] == {"trial": 2, "all": 2}
    assert (result["items"][0]["offers"], result["items"][0]["forecasts"]) == (2, 3)
    assert (await client.get(URL, headers=admin, params={"q": "%"})).json()["total"] == 0
    assert (await client.get(URL + "?status=expired", headers=admin)).json()["total"] == 0
    assert (await client.get(URL + "?size=1&page=2", headers=admin)).json()["items"] == result["items"]


async def test_access_lifecycle_and_audit(sandbox, admin, signup):
    client, sessions = sandbox
    user = await signup(client, "buyer@example.org")
    await client.post("offers", headers=user, json=QUOTE)
    company = (await client.get(URL, headers=admin)).json()["items"][0]
    path = f"{URL}/{company['id']}"
    url = path + "/access"

    async def change(action, version, **kwargs):
        return await client.post(url, headers=admin, json={"action": action, "version": version, **kwargs})

    for days in (0, 3661, 0.5, True, None):
        assert (await change("renew", 0, days=days)).status_code == 422
    assert (await change("suspend", 0, days=1)).status_code == 422
    assert (await change("trial", 0, days=5)).json()["is_trial"]
    assert (await change("suspend", 1)).status_code == 200
    assert (await client.get("auth/me", headers=user)).json()["suspended"]
    assert (await client.get("offers", headers=user)).status_code == 200
    assert (await client.delete("offers/1", headers=user)).status_code == 403
    assert (await client.delete("forecast/1", headers=user)).status_code == 403
    assert (await client.post("offers", headers=user, json=QUOTE)).status_code == 403
    assert (await client.post("forecast/run?territory_id=1", headers=user)).status_code == 403
    paid = (await change("renew", 2, days=30)).json()
    assert paid["suspended"] and not paid["is_trial"]
    assert (await change("renew", 2, days=30)).status_code == 409
    assert (await change("trial", 3, days=7)).status_code == 409
    assert (await change("resume", 3)).status_code == 200
    assert (await client.post("offers", headers=user, json=QUOTE)).status_code == 201
    result = (await client.get(URL + "?status=paid", headers=admin)).json()
    assert result["total"] == 1
    assert datetime.fromisoformat(paid["access_until"]) - datetime.fromisoformat(company["access_until"]) == timedelta(days=35)
    async with sessions() as db:
        c = await db.get(Company, company["id"])
        c.access_until = datetime.now(timezone.utc) - timedelta(days=5)
        await db.commit()
    assert (await client.get(URL + "?status=expired", headers=admin)).json()["total"] == 1
    async with sessions() as db:
        now = datetime.now(timezone.utc)
        end = await renew(db, "buyer@example.org", 3)
        assert end >= now + timedelta(days=3)
    history = (await client.get(path + "/history", headers=admin)).json()
    assert (await client.get("admin/history", headers=admin)).json() == history
    assert [row["action"] for row in history] == ["renew", "resume", "renew", "suspend", "trial"]
    assert history[0]["actor"] == "CLI" and history[1]["actor"] == OWNER
