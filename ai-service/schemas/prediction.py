from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Any, Optional
from datetime import date


class SeedDataInput(BaseModel):
    name: str
    price: float = Field(gt=0, allow_inf_nan=False)
    date: date


class NewsInput(BaseModel):
    title: str
    content: str
    date: date


class ExchangeRateInput(BaseModel):
    date: date
    rate: float = Field(gt=0, allow_inf_nan=False)


class PredictionInput(BaseModel):
    seed_data: List[SeedDataInput]
    news_data: List[NewsInput]
    forecast_period: int = 30
    exchange_rates: Optional[List[ExchangeRateInput]] = None
    oil_prices: Optional[List[ExchangeRateInput]] = None


    @field_validator("seed_data")
    @classmethod
    def validate_history(cls, rows):
        if len({row.date for row in rows}) < 10:
            raise ValueError("Нужно минимум 10 разных дат")
        if len({row.name for row in rows}) != 1:
            raise ValueError("Данные должны относиться к одной культуре")
        return rows


class PredictionOutput(BaseModel):
    forecast: List[Dict[str, Any]]
    confidence_interval: Optional[Dict[str, Any]]
    model_info: Dict[str, Any]
    execution_time: float