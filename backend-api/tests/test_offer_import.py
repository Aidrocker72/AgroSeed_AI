from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from database.models import User
from services.offer_import import ImportProblem, MAX_BYTES, parse_upload


HEADER = "Культура и сорт;Поставщик;Дата цены;Вес, кг;Цена упаковки, ₽"
ROW = "Соя;Агро;02.05.2026;25,5;3 500,50"


def excel_file():
    book = Workbook()
    sheet = book.active
    sheet.append(HEADER.split(";"))
    sheet.append(["Соя", "Агро", datetime(2026, 5, 2), 25.5, 3500.50])
    sheet.append(["Соя", "Агро", datetime(2026, 5, 2), 25.5, "=1+2"])
    book.create_sheet("Другой лист").append(["Не импортировать"])
    data = BytesIO()
    book.save(data)
    return data.getvalue()


def test_excel_and_formula():
    valid, errors = parse_upload(excel_file(), "xlsx")
    assert len(valid) == 1
    assert valid[0][1].offered_on.isoformat() == "2026-05-02"
    assert str(valid[0][1].weight_kg) == "25.5"
    assert errors[0]["line"] == 3


def test_cp1251_reordered_headers():
    data = 'Дата,Поставщик,Сорт,"Цена, руб","Вес, кг"\n2026-05-02,Агро,Соя,"3500,50",25'
    valid, errors = parse_upload(data.encode("cp1251"), "csv")
    assert not errors
    assert str(valid[0][1].price_rub) == "3500.50"


@pytest.mark.parametrize("data,kind", [
    (b"not an excel file", "xlsx"), (b"", "csv"), (b"x;y;z", "csv"),
    ((HEADER + ";Сорт\n" + ROW).encode(), "csv"),
    ((HEADER + ("\n" + ROW) * 1001).encode(), "csv"),
])
def test_bad_files(data, kind):
    with pytest.raises(ImportProblem):
        parse_upload(data, kind)


async def test_preview_commit_and_repeat(sandbox, signup):
    client, _ = sandbox
    headers = await signup(client, "farm@example.org")
    second = await signup(client, "second@example.org")
    invalid = "Соя;Агро;31.02.2026;0;1 2"
    data = "\n".join([HEADER, ROW, ROW, invalid, ROW.replace("3 500", "3 600")]).encode("utf-8-sig")
    url = "offers/import/preview?kind=csv"
    preview = (await client.post(url, headers=headers, content=data)).json()
    assert [r["duplicate"] for r in preview["rows"]] == [False, True, False]
    assert preview["errors"][0]["line"] == 4
    assert len(preview["errors"][0]["messages"]) == 3
    assert (await client.get("offers", headers=headers)).json() == []
    batch = {"offers": [r["offer"] for r in preview["rows"]]}
    invalid_batch = {"offers": batch["offers"] + [dict(batch["offers"][0], company_id=9)]}
    assert (await client.post("offers/import", headers=headers, json=invalid_batch)).status_code == 422
    assert (await client.get("offers", headers=headers)).json() == []
    response = await client.post("offers/import", headers=headers, json=batch)
    assert len(response.json()) == 2
    assert (await client.post("offers/import", headers=headers, json=batch)).json() == []
    assert all(r["duplicate"] for r in (await client.post(url, headers=headers, content=data)).json()["rows"])
    other = await client.post(url, headers=second, content=data)
    assert not other.json()["rows"][0]["duplicate"]
    assert (await client.get("offers", headers=second)).json() == []
    assert (await client.post(url, headers=headers, content=b"x" * (MAX_BYTES + 1))).status_code == 413


async def test_access_required(sandbox, signup):
    client, sessions = sandbox
    headers = await signup(client, "expired@example.org")
    async with sessions() as db:
        user = await db.scalar(select(User))
        user.company.access_until = datetime.now(timezone.utc) - timedelta(days=1)
        await db.commit()
    for path in ["offers/import/preview?kind=csv", "offers/import"]:
        assert (await client.post(path, headers=headers, json={})).status_code == 403
        assert (await client.post(path, json={})).status_code in (401, 403)


async def test_excel_preview_and_save(sandbox, signup):
    client, _ = sandbox
    headers = await signup(client, "excel@example.org")
    response = await client.post("offers/import/preview?kind=xlsx", headers=headers, content=excel_file())
    assert response.status_code == 200
    preview = response.json()
    assert len(preview["rows"]) == len(preview["errors"]) == 1
    assert preview["errors"][0]["line"] == 3
    offer = preview["rows"][0]["offer"]
    assert offer["offered_on"] == "2026-05-02"
    result = await client.post("offers/import", headers=headers, json={"offers": [offer]})
    assert result.status_code == 200 and result.json()[0]["supplier"] == "Агро"
    check = await client.post("offers/import/preview?kind=csv", headers=headers,
                              content=(HEADER + "\n" + ROW).encode())
    assert check.json()["rows"][0]["duplicate"]
