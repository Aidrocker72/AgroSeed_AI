"""Extend access from the later of now and the current expiry, under a row lock."""
import argparse
import asyncio
from services.subscriptions import change_access

from sqlalchemy import select
from database.connection import AsyncSessionLocal, engine
from database.models import Company, User


async def renew(db, email: str, days: int):
    if not 1 <= days <= 3660:
        raise ValueError("Укажите от 1 до 3660 дней")
    company = await db.scalar(
        select(Company).join(User).where(User.email == email, User.is_admin.is_(False)).with_for_update(of=Company)
    )
    if company is None:
        raise ValueError("Аккаунт не найден")
    change_access(db, company, "renew", days, actor_id=None)
    await db.commit()
    return company.access_until


async def main():
    parser = argparse.ArgumentParser(description="Продлить доступ компании по email пользователя")
    parser.add_argument("email")
    parser.add_argument("days", type=int)
    args = parser.parse_args()
    try:
        async with AsyncSessionLocal() as db:
            print("Доступ до", await renew(db, args.email, args.days))
    except ValueError as exc:
        parser.error(str(exc))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
