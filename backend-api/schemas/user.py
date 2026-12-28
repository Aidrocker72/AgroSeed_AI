from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    email: str


class UserCreate(UserBase):
    password: str


class Registration(UserCreate):
    company_name: str = Field(default="Моя компания", max_length=150, pattern=r"\S")


class UserUpdate(BaseModel):
    email: Optional[str] = None


class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
