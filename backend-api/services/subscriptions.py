from datetime import datetime, timedelta, timezone

from database.models import AccessEvent, Company


def change_access(db, company: Company, action: str, days: int | None, actor_id: int | None):
    """Caller holds a row lock and commits both the subscription and the event."""
    previous = company.expires_utc
    if action in ("renew", "trial"):
        if days is None or not 1 <= days <= 3660:
            raise ValueError("Укажите от 1 до 3660 дней")
        if action == "trial" and not company.is_trial:
            raise ValueError("Пробный срок уже завершён переходом на подписку")
        try:
            company.access_until = max(previous, datetime.now(timezone.utc)) + timedelta(days=days)
        except OverflowError as exc:
            raise ValueError("Дата окончания вне допустимого диапазона") from exc
        company.is_trial = action == "trial"
    elif action in ("suspend", "resume"):
        if company.suspended == (action == "suspend"):
            raise ValueError("Компания уже в этом режиме")
        company.suspended = action == "suspend"
    else:
        raise ValueError("Неизвестное действие")
    company.access_version += 1
    db.add(AccessEvent(
        company_id=company.id, actor_id=actor_id, action=action, days=days,
        previous_until=previous, access_until=company.expires_utc,
    ))
