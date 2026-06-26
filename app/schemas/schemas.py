from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class CompanyCreate(BaseModel):
    name: str = Field(..., max_length=200)


class CompanyUpdate(BaseModel):
    name: Optional[str] = None


class CompanyOut(BaseModel):
    id: int
    name: str
    outlet_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


class OutletCreate(BaseModel):
    name: str = Field(..., max_length=200)
    company_id: Optional[int] = None
    google_account_email: Optional[str] = None
    google_location_id: Optional[str] = None
    google_account_id: Optional[int] = None
    timezone: str = "UTC"
    accent_color: str = "#D4645C"
    post_time: str = "09:00"


class OutletUpdate(BaseModel):
    name: Optional[str] = None
    company_id: Optional[int] = None
    google_account_email: Optional[str] = None
    google_location_id: Optional[str] = None
    google_account_id: Optional[int] = None
    timezone: Optional[str] = None
    accent_color: Optional[str] = None
    post_time: Optional[str] = None
    is_active: Optional[bool] = None


class OutletOut(BaseModel):
    id: int
    name: str
    company_id: Optional[int]
    google_account_email: Optional[str]
    google_location_id: Optional[str]
    google_account_id: Optional[int]
    is_active: bool
    timezone: str
    accent_color: str
    post_time: str
    has_oauth: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class GoogleAccountOut(BaseModel):
    id: int
    email: Optional[str]
    has_token: bool = False
    outlet_count: int = 0

    class Config:
        from_attributes = True


class TemplateCreate(BaseModel):
    name: str = Field(..., max_length=100)
    body_template: str
    cta_type: str = "LEARN_MORE"
    cta_url: Optional[str] = None
    topic_type: str = "STANDARD"


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    body_template: Optional[str] = None
    cta_type: Optional[str] = None
    cta_url: Optional[str] = None
    topic_type: Optional[str] = None
    is_active: Optional[bool] = None


class TemplateOut(BaseModel):
    id: int
    outlet_id: int
    name: str
    body_template: str
    cta_type: str
    cta_url: Optional[str]
    topic_type: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class SpecialCreate(BaseModel):
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    price: Optional[float] = None
    original_price: Optional[float] = None
    post_date: date
    template_id: Optional[int] = None


class SpecialUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    original_price: Optional[float] = None


class SpecialOut(BaseModel):
    id: int
    outlet_id: int
    template_id: Optional[int]
    title: str
    description: Optional[str]
    price: Optional[float]
    original_price: Optional[float]
    discount_pct: Optional[int] = None
    image_path: Optional[str]
    post_date: date
    is_posted: bool
    posted_at: Optional[datetime]
    status: str
    error_log: Optional[str]
    retry_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class PostLogOut(BaseModel):
    id: int
    outlet_id: int
    special_id: int
    status: str
    gbp_response: Optional[str]
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_outlets: int
    active_outlets: int
    posted_today: int
    pending_today: int
    failed_today: int
    total_posts: int
