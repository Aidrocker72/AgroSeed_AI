from services.seed import seed_territories


async def test_read_only_territories(sandbox, signup):
    client, sessions = sandbox
    async with sessions() as db:
        await seed_territories(db)
        await seed_territories(db)
    headers = await signup(client, "buyer@example.org")
    rows = (await client.get("territories/", headers=headers)).json()
    assert rows and len({row["name"] for row in rows}) == len(rows)
    url = f"territories/{rows[0]['id']}"
    assert (await client.get(url, headers=headers)).json() == rows[0]
    assert (await client.get("territories/0", headers=headers)).status_code == 404
    for method, path in [("POST", "territories/"), ("PUT", url), ("DELETE", url)]:
        assert (await client.request(method, path, headers=headers)).status_code == 405
