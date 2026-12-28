from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.access import admin_user
from database.connection import get_db_session
from database.models import AccessEvent, Company, Forecast, Offer, User
from services.subscriptions import change_access


def no_store(response: Response):
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(dependencies=[Depends(admin_user), Depends(no_store)])
# The operator's own workspace is never a customer or a target of access changes.
customer = ~select(User.id).where(User.company_id == Company.id, User.is_admin).correlate(Company).exists()


class AccessChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["renew", "trial", "suspend", "resume"]
    version: int = Field(ge=0, strict=True)
    days: int | None = Field(default=None, ge=1, le=3660, strict=True)

    @model_validator(mode="after")
    def check_days(self):
        if (self.action in ("renew", "trial")) != (self.days is not None):
            raise ValueError("Дни указываются только для продления")
        return self


def utc(value):
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


@router.get("/companies")
async def companies(
    q: str = Query("", max_length=150),
    status: Literal["all", "trial", "paid", "expired", "suspended"] = "all",
    page: int = Query(1, ge=1, le=1_000_000),
    size: int = Query(15, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
):
    now = datetime.now(timezone.utc)
    state = case(
        (Company.suspended, "suspended"),
        (Company.access_until <= now, "expired"),
        (Company.is_trial, "trial"),
        else_="paid",
    )
    counts = dict((await db.execute(
        select(state, func.count()).select_from(Company).where(customer).group_by(state)
    )).all())
    filters = [customer]
    if status != "all":
        filters.append(state == status)
    if term := q.strip():
        email_match = select(User.id).where(
            User.company_id == Company.id, User.email.icontains(term, autoescape=True)
        ).exists()
        filters.append(or_(Company.name.icontains(term, autoescape=True), email_match))
    total = await db.scalar(select(func.count()).select_from(Company).where(*filters))
    # Count the two kinds of records independently to avoid multiplying joined rows.
    offers = select(func.count(Offer.id)).where(Offer.company_id == Company.id).scalar_subquery()
    forecasts = select(func.count(Forecast.id)).join(User).where(User.company_id == Company.id).scalar_subquery()
    query = select(Company, state, offers, forecasts).where(*filters).order_by(
        Company.id.desc()
    ).offset((page-1)*size).limit(size)
    rows = (await db.execute(query)).all()
    ids = [row[0].id for row in rows]
    contacts = {key: [] for key in ids}
    for key, email, created in await db.execute(
        select(User.company_id, User.email, User.created_at).where(User.company_id.in_(ids)).order_by(User.id)
    ):
        contacts[key].append({"email": email, "created_at": utc(created)})
    return {
        "summary": {**counts, "all": sum(counts.values())},
        "total": total,
        "items": [{
            "id": company.id, "name": company.name, "version": company.access_version,
            "status": label, "is_trial": company.is_trial, "access_until": company.expires_utc,
            "contacts": contacts[company.id], "offers": prices, "forecasts": predictions,
        } for company, label, prices, predictions in rows],
    }


@router.get("/history")
@router.get("/companies/{company_id}/history")
async def history(company_id: int | None = None, db: AsyncSession = Depends(get_db_session)):
    query = select(AccessEvent, User.email, Company.name).join(
        Company, AccessEvent.company_id == Company.id
    ).outerjoin(User, AccessEvent.actor_id == User.id).where(customer)
    if company_id is not None:
        if not await db.scalar(select(Company.id).where(Company.id == company_id, customer)):
            raise HTTPException(404, "Компания не найдена")
        query = query.where(AccessEvent.company_id == company_id)
    query = query.order_by(AccessEvent.id.desc()).limit(50)
    return [{
        "id": event.id, "company": name, "company_id": event.company_id,
        "action": event.action, "days": event.days, "actor": email or "CLI",
        "created_at": utc(event.created_at), "previous_until": utc(event.previous_until),
        "access_until": utc(event.access_until),
    } for event, email, name in await db.execute(query)]


@router.post("/companies/{company_id}/access")
async def update_access(
    company_id: int, data: AccessChange, actor: User = Depends(admin_user),
    db: AsyncSession = Depends(get_db_session),
):
    company = await db.scalar(
        select(Company).where(Company.id == company_id, customer).with_for_update()
    )
    if company is None:
        raise HTTPException(404, "Компания не найдена")
    if data.version != company.access_version:
        raise HTTPException(409, "Доступ уже изменён. Обновите список и проверьте срок.")
    try:
        change_access(db, company, data.action, data.days, actor.id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    await db.commit()
    return {"version": company.access_version, "access_until": company.expires_utc,
            "suspended": company.suspended, "is_trial": company.is_trial}
