from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth.access import active_user
from auth.jwt import JWTAuth
from database.connection import get_db_session
from database.models import Offer, User


router = APIRouter()
current_user = JWTAuth().get_current_user


class OfferInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    supplier: str = Field(min_length=1, max_length=120)
    product: str = Field(min_length=1, max_length=160)
    offered_on: date
    weight_kg: Decimal = Field(gt=0, max_digits=10, decimal_places=3)
    price_rub: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class OfferOutput(OfferInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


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
async def delete_offer(offer_id: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db_session)):
    offer = await db.scalar(select(Offer).where(Offer.company_id == user.company_id, Offer.id == offer_id))
    if offer is None:
        raise HTTPException(404, "Предложение не найдено")
    await db.delete(offer)
    await db.commit()
