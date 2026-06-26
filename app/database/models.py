import json
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, Date, Text, Integer, Float, JSON, Enum as SAEnum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.session import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    outlets = relationship("Outlet", back_populates="company", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Company {self.id}: {self.name}>"


class GoogleAccount(Base):
    __tablename__ = "google_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[Optional[str]] = mapped_column(String(320))
    oauth_token_json: Mapped[Optional[str]] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    outlets = relationship("Outlet", back_populates="google_account")

    def set_oauth_token(self, token_dict: dict):
        self.oauth_token_json = json.dumps(token_dict)

    def get_oauth_token(self) -> Optional[dict]:
        if self.oauth_token_json:
            return json.loads(self.oauth_token_json)
        return None

    def __repr__(self):
        return f"<GoogleAccount {self.id}: {self.email}>"


class Outlet(Base):
    __tablename__ = "outlets"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[Optional[int]] = mapped_column(ForeignKey("companies.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    google_account_email: Mapped[Optional[str]] = mapped_column(String(320))
    google_location_id: Mapped[Optional[str]] = mapped_column(String(200))
    google_account_id: Mapped[Optional[int]] = mapped_column(ForeignKey("google_accounts.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    accent_color: Mapped[str] = mapped_column(String(7), default="#D4645C")
    post_time: Mapped[str] = mapped_column(String(5), default="09:00")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    fb_page_id: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    ig_business_id: Mapped[Optional[str]] = mapped_column(String(200), default=None)
    fb_page_token: Mapped[Optional[str]] = mapped_column(Text, default=None)

    company = relationship("Company", back_populates="outlets")
    templates = relationship("Template", back_populates="outlet", cascade="all, delete-orphan")
    specials = relationship("DailySpecial", back_populates="outlet", cascade="all, delete-orphan")
    google_account = relationship("GoogleAccount", back_populates="outlets")
    reviews = relationship("Review", back_populates="outlet", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Outlet {self.id}: {self.name}>"


class Template(Base):
    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    name: Mapped[str] = mapped_column(String(100))
    body_template: Mapped[str] = mapped_column(Text)
    cta_type: Mapped[str] = mapped_column(String(20), default="LEARN_MORE")
    cta_url: Mapped[Optional[str]] = mapped_column(String(500))
    topic_type: Mapped[str] = mapped_column(String(20), default="STANDARD")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    outlet = relationship("Outlet", back_populates="templates")

    def __repr__(self):
        return f"<Template {self.id}: {self.name}>"


class DailySpecial(Base):
    __tablename__ = "daily_specials"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    template_id: Mapped[Optional[int]] = mapped_column(ForeignKey("templates.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text)
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    original_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    image_path: Mapped[Optional[str]] = mapped_column(String(500))
    source_image_path: Mapped[Optional[str]] = mapped_column(String(500))
    post_date: Mapped[date] = mapped_column(Date)
    is_posted: Mapped[bool] = mapped_column(Boolean, default=False)
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    gbp_post_id: Mapped[Optional[str]] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    error_log: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    platforms: Mapped[Optional[str]] = mapped_column(String(100), default="google")
    platform_post_ids: Mapped[Optional[str]] = mapped_column(Text, default=None)

    outlet = relationship("Outlet", back_populates="specials")
    template = relationship("Template")

    @property
    def discount_pct(self) -> Optional[int]:
        if self.price and self.original_price and self.original_price > 0:
            return int(round((1 - self.price / self.original_price) * 100))
        return None

    def __repr__(self):
        return f"<DailySpecial {self.id}: {self.title} ({self.post_date})>"


class PostLog(Base):
    __tablename__ = "post_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    special_id: Mapped[int] = mapped_column(ForeignKey("daily_specials.id"))
    status: Mapped[str] = mapped_column(String(20))
    gbp_response: Mapped[Optional[str]] = mapped_column(Text)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    reviewer_name: Mapped[Optional[str]] = mapped_column(String(200))
    star_rating: Mapped[int] = mapped_column(Integer)
    comment: Mapped[Optional[str]] = mapped_column(Text)
    gbp_review_id: Mapped[Optional[str]] = mapped_column(String(200))
    reply_draft: Mapped[Optional[str]] = mapped_column(Text, default=None)
    is_replied: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    outlet = relationship("Outlet", back_populates="reviews")

    def __repr__(self):
        return f"<Review {self.id}: {self.reviewer_name} ({self.star_rating}*)"
