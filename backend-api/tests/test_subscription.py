from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

from sqlalchemy import select
from database.models import Forecast, User, Territory
from renew import renew
from routers.forecast import forecast_service


async def test_separate_companies_and_private_history(sandbox, signup):
    client, sessions = sandbox
    first = await signup(client, "first@example.org")
    second = await signup(client, "second@example.org")
    async with sessions() as db:
        a, b = (await db.scalars(select(User).order_by(User.id))).all()
        assert a.company_id != b.company_id
        db.add(Territory(id=1, name="Регион"))
        db.add(Forecast(user_id=a.id, territory_id=1, raw_data={}, ai_result={}))
        await db.commit()
    assert (await client.get("forecast/list", headers=second)).json() == []
    assert (await client.get("forecast/1", headers=second)).status_code == 404
    assert (await client.delete("forecast/1", headers=second)).status_code == 404
    assert (await client.get("forecast/1", headers=first)).status_code == 200


async def test_expiry_and_renewal_with_same_token(sandbox, signup, monkeypatch):
    client, sessions = sandbox
    email = "owner@example.org"
    headers = await signup(client, email)
    info = (await client.get("auth/me", headers=headers)).json()
    assert info["active"] and info["is_trial"] and info["company"] == "Агро"
    now = datetime.now(timezone.utc)
    assert timedelta(days=13) < datetime.fromisoformat(info["access_until"].replace("Z", "+00:00")) - now <= timedelta(days=14)
    async with sessions() as db:
        user = await db.scalar(select(User))
        user.company.access_until = now - timedelta(days=2)
        await db.commit()
    seeds = AsyncMock(return_value=[])
    monkeypatch.setattr(forecast_service, "get_seed_data", seeds)
    url = "forecast/run?territory_id=1"
    assert (await client.post(url, headers=headers)).status_code == 403
    seeds.assert_not_called()
    assert (await client.get("forecast/list", headers=headers)).status_code == 200
    async with sessions() as db:
        end = await renew(db, email, 30)
        assert end >= now + timedelta(days=30)
        assert await renew(db, email, 5) == end + timedelta(days=5)
    info = (await client.get("auth/me", headers=headers)).json()
    assert info["active"] and not info["is_trial"]
    assert (await client.post(url, headers=headers)).status_code == 404
    seeds.assert_awaited_once()


async def test_offers_are_scoped_and_expired_company_keeps_history(sandbox, signup):
    client, sessions = sandbox
    first = await signup(client, "farm@example.org")
    second = await signup(client, "other@example.org")
    quote = dict(product="Пшеница А", supplier="Семена", offered_on="2026-03-01",
                 price_rub="1250.50", weight_kg="25.000")
    for override in ({"company_id": 1}, {"weight_kg": 0}, {"price_rub": -1}, {"supplier": " "}):
        assert (await client.post("offers", headers=first, json=quote | override)).status_code == 422
    response = await client.post("offers", headers=first, json=quote)
    assert response.status_code == 201
    assert response.json()["price_rub"] == "1250.50"
    assert (await client.get("offers", headers=second)).json() == []
    assert (await client.delete("offers/1", headers=second)).status_code == 404
    async with sessions() as db:
        user = await db.scalar(select(User).where(User.email == "farm@example.org"))
        user.company.access_until = datetime.now(timezone.utc) - timedelta(hours=1)
        await db.commit()
    assert (await client.post("offers", headers=first, json=quote)).status_code == 403
    assert len((await client.get("offers", headers=first)).json()) == 1
    assert (await client.delete("offers/1", headers=first)).status_code == 204
