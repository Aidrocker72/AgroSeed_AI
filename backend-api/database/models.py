from sqlalchemy import Column, Boolean, Integer, String, Date, DateTime, Text, ForeignKey, JSON, Numeric
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime, timezone

Base = declarative_base()

_now = lambda: datetime.now(timezone.utc)


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    access_until = Column(DateTime(timezone=True), nullable=False)
    is_trial = Column(Boolean, nullable=False)

    suspended = Column(Boolean, nullable=False, default=False)
    access_version = Column(Integer, nullable=False, default=0)

    @property
    def expires_utc(self):
        if self.access_until.tzinfo is None:
            return self.access_until.replace(tzinfo=timezone.utc)
        return self.access_until.astimezone(timezone.utc)

    @property
    def active(self):
        return not self.suspended and self.expires_utc > _now()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    company = relationship("Company", lazy="joined")
    email = Column(String, unique=True, index=True, nullable=False)
    is_admin = Column(Boolean, nullable=False, default=False)
    admin_session = Column(String(64))
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now)

    forecasts = relationship("Forecast", back_populates="user")


class Territory(Base):
    __tablename__ = "territories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    seed_data = relationship("SeedData", back_populates="territory")
    news = relationship("News", back_populates="territory")
    forecasts = relationship("Forecast", back_populates="territory")


class SeedData(Base):
    __tablename__ = "seed_data"

    id = Column(Integer, primary_key=True, index=True)
    territory_id = Column(Integer, ForeignKey("territories.id"), nullable=False)
    name = Column(String, nullable=False)
    price = Column(Numeric(12, 2), nullable=False)
    date = Column(DateTime(timezone=True), default=_now, nullable=False)

    territory = relationship("Territory", back_populates="seed_data")


class News(Base):
    __tablename__ = "news"

    id = Column(Integer, primary_key=True, index=True)
    territory_id = Column(Integer, ForeignKey("territories.id"), nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    date = Column(DateTime(timezone=True), default=_now, nullable=False)

    territory = relationship("Territory", back_populates="news")


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    territory_id = Column(Integer, ForeignKey("territories.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    raw_data = Column(JSON, nullable=False)
    ai_result = Column(JSON, nullable=False)

    user = relationship("User", back_populates="forecasts")
    territory = relationship("Territory", back_populates="forecasts")


class Offer(Base):
    __tablename__ = "offers"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    supplier = Column(String(120), nullable=False)
    product = Column(String(160), nullable=False)
    offered_on = Column(Date, nullable=False)
    weight_kg = Column(Numeric(10, 3), nullable=False)
    price_rub = Column(Numeric(12, 2), nullable=False)


class AccessEvent(Base):
    __tablename__ = "access_events"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(16), nullable=False)
    days = Column(Integer)
    previous_until = Column(DateTime(timezone=True), nullable=False)
    access_until = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
