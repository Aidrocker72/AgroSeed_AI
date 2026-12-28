from unittest.mock import AsyncMock

from database.models import Territory
from routers.forecast import forecast_service


async def test_demo_forecast_lifecycle(sandbox, signup, monkeypatch):
    client, sessions = sandbox
    headers = await signup(client, "farm@example.org")
    async with sessions() as db:
        db.add(Territory(id=1, name="Регион"))
        await db.commit()
    rows = [{"date": f"2025-01-{i:02}", "name": "Соя", "price": 100} for i in range(1, 15)]
    for name, result in [
        ("get_seed_data", rows), ("get_exchange_rates", []), ("get_oil_prices", []),
        ("run_ai_prediction", {"forecast": [{"predicted_price": 99}]})
    ]:
        monkeypatch.setattr(forecast_service, name, AsyncMock(return_value=result))
    url = "forecast/run?territory_id=1&crop_name=Соя"
    assert (await client.post(url + "&forecast_period=0", headers=headers)).status_code == 422
    response = await client.post(url, headers=headers)
    assert response.status_code == 200
    saved = response.json()
    assert saved["raw_data"]["data_mode"] == "demo"
    assert saved["raw_data"]["crop_name"] == "Соя"
    assert (await client.get("forecast/list", headers=headers)).json() == [saved]
    path = f"forecast/{saved['id']}"
    assert (await client.get(path, headers=headers)).json() == saved
    assert (await client.delete(path, headers=headers)).status_code == 204
    assert (await client.get(path, headers=headers)).status_code == 404
