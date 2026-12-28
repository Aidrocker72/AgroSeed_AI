"""Local provisioning only. Never promote an existing self-registered client."""
import argparse
import asyncio
from datetime import datetime, timezone
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database.connection import AsyncSessionLocal, engine
from database.models import Company, User
from services.auth import AuthService


async def provision(db, email: str, password: str, *, reset=False):
    email = email.strip()
    if email.count("@") != 1 or not all(email.split("@")) or any(c.isspace() for c in email):
        raise ValueError("Укажите почту владельца")
    if len(password) < 12 or len(password.encode()) > 72 or not password.strip():
        raise ValueError("Пароль должен содержать минимум 12 символов и не более 72 байт UTF-8")
    user = await db.scalar(select(User).where(User.email == email))
    if reset:
        if not user or not user.is_admin:
            raise ValueError("Аккаунт администратора не найден")
    else:
        if user:
            raise ValueError("Эта почта уже занята. Используйте отдельную почту для администратора.")
        company = Company(name="Администрация", access_until=datetime.now(timezone.utc), is_trial=False)
        user = User(email=email, company=company, is_admin=True)
        db.add(user)
    user.password_hash = AuthService().hash_password(password)
    user.admin_session = None
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ValueError("Не удалось создать аккаунт. Проверьте почту.") from exc


async def main():
    parser = argparse.ArgumentParser(description="Служебный аккаунт AgroSeed AI")
    parser.add_argument("action", choices=("create", "reset-password"))
    parser.add_argument("email")
    args = parser.parse_args()
    password = getpass("Новый пароль: ")
    if password != getpass("Повторите пароль: "):
        parser.error("Пароли не совпадают")
    try:
        async with AsyncSessionLocal() as db:
            await provision(db, args.email, password, reset=args.action == "reset-password")
        print("Готово. Войдите на сайт с указанной почтой и паролем.")
    except ValueError as exc:
        parser.error(str(exc))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
