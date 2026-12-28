from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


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


class OfferBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    offers: list[OfferInput] = Field(min_length=1, max_length=1000)
