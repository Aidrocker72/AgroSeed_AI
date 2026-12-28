from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.access import active_user, writable_user
from auth.jwt import JWTAuth
from database.connection import get_db_session
from database.models import Company, Offer, User
from schemas.offer import OfferBatch, OfferInput, OfferOutput
from services.offer_import import MAX_BYTES, ImportProblem, parse_upload


router = APIRouter()
current_user = JWTAuth().get_current_user


@router.get("", response_model=list[OfferOutput])
async def list_offers(user: User = Depends(current_user), db: AsyncSession = Depends(get_db_session)):
    query = select(Offer).where(Offer.company_id == user.company_id).order_by(
        Offer.offered_on.desc(), Offer.id.desc()
    )
    return (await db.scalars(query)).all()


@router.post("", response_model=OfferOutput, status_code=201)
async def add_offer(body: OfferInput, user: User = Depends(active_user), db: AsyncSession = Depends(get_db_session)):
    offer = Offer(company_id=user.company_id, **body.model_dump())
    db.add(offer)
    await db.commit()
    return offer


@router.delete("/{offer_id}", status_code=204)
async def delete_offer(offer_id: int, user: User = Depends(writable_user), db: AsyncSession = Depends(get_db_session)):
    offer = await db.scalar(select(Offer).where(Offer.company_id == user.company_id, Offer.id == offer_id))
    if offer is None:
        raise HTTPException(404, "Предложение не найдено")
    await db.delete(offer)
    await db.commit()


def _key(row):
    return row.product, row.supplier, row.offered_on, row.weight_kg, row.price_rub


async def _existing(db, company_id, dates):
    query = select(Offer).where(Offer.company_id == company_id, Offer.offered_on.in_(dates))
    return {_key(row) for row in await db.scalars(query)}


@router.post("/import/preview")
async def preview_import(
    request: Request,
    kind: Literal["csv", "xlsx"],
    user: User = Depends(active_user),
    db: AsyncSession = Depends(get_db_session),
):
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Размер файла не должен превышать 2 МБ.")
        data.extend(chunk)
    try:
        valid, errors = await run_in_threadpool(parse_upload, bytes(data), kind)
    except ImportProblem as exc:
        raise HTTPException(422, str(exc)) from exc

    seen = await _existing(db, user.company_id, {row.offered_on for _, row in valid})
    rows = []
    for line, offer in valid:
        key = _key(offer)
        rows.append({"line": line, "duplicate": key in seen, "offer": offer.model_dump(mode="json")})
        seen.add(key)
    return {"rows": rows, "errors": errors}


@router.post("/import", response_model=list[OfferOutput])
async def save_import(
    batch: OfferBatch,
    user: User = Depends(active_user),
    db: AsyncSession = Depends(get_db_session),
):
    # Serialize simultaneous imports for this company and recheck after preview.
    await db.scalar(select(Company.id).where(Company.id == user.company_id).with_for_update())
    seen = await _existing(db, user.company_id, {row.offered_on for row in batch.offers})
    added = []
    for row in batch.offers:
        key = _key(row)
        if key not in seen:
            added.append(Offer(company_id=user.company_id, **row.model_dump()))
            seen.add(key)
    db.add_all(added)
    await db.commit()
    return added
