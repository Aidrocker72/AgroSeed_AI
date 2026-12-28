import pytest
from httpx import AsyncClient
from main import app


@pytest.mark.parametrize("endpoint", ["train", "predict"])
async def test_short_history_rejected(endpoint):
    rows = [{"date": f"2025-01-{i:02}", "name": "Соя", "price": 100} for i in range(1, 10)]
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(f"/predict/{endpoint}", json={
            "seed_data": rows + [rows[-1]], "news_data": [],
        })
    assert response.status_code == 422
