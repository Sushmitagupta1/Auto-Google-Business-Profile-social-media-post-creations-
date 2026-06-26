from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Outlet, GoogleAccount
from app.schemas.schemas import OutletCreate, OutletUpdate


async def get_outlets(db: AsyncSession) -> List[Outlet]:
    result = await db.execute(
        select(Outlet)
        .options(selectinload(Outlet.google_account), selectinload(Outlet.templates), selectinload(Outlet.company))
        .order_by(Outlet.name)
    )
    return list(result.scalars().all())


async def get_outlets_by_company(db: AsyncSession, company_id: int) -> List[Outlet]:
    result = await db.execute(
        select(Outlet)
        .options(selectinload(Outlet.google_account), selectinload(Outlet.templates))
        .where(Outlet.company_id == company_id)
        .order_by(Outlet.name)
    )
    return list(result.scalars().all())


async def get_active_outlets(db: AsyncSession) -> List[Outlet]:
    result = await db.execute(
        select(Outlet).options(selectinload(Outlet.google_account))
        .where(Outlet.is_active == True).order_by(Outlet.name)
    )
    return list(result.scalars().all())


async def get_outlet(db: AsyncSession, outlet_id: int) -> Optional[Outlet]:
    result = await db.execute(
        select(Outlet).options(selectinload(Outlet.google_account))
        .where(Outlet.id == outlet_id)
    )
    return result.scalar_one_or_none()


async def create_outlet(db: AsyncSession, data: OutletCreate) -> Outlet:
    outlet = Outlet(
        name=data.name,
        company_id=data.company_id,
        google_account_email=data.google_account_email,
        google_location_id=data.google_location_id,
        google_account_id=data.google_account_id,
        timezone=data.timezone,
        accent_color=data.accent_color,
        post_time=data.post_time,
    )
    db.add(outlet)
    await db.commit()
    await db.refresh(outlet)
    return outlet


async def update_outlet(db: AsyncSession, outlet_id: int, data: OutletUpdate) -> Optional[Outlet]:
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        return None
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(outlet, key, value)
    await db.commit()
    await db.refresh(outlet)
    return outlet


async def delete_outlet(db: AsyncSession, outlet_id: int) -> bool:
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        return False
    outlet.is_active = False
    await db.commit()
    return True


async def get_google_accounts(db: AsyncSession) -> List[GoogleAccount]:
    result = await db.execute(
        select(GoogleAccount).options(selectinload(GoogleAccount.outlets)).order_by(GoogleAccount.id)
    )
    return list(result.scalars().all())


async def get_google_account(db: AsyncSession, account_id: int) -> Optional[GoogleAccount]:
    result = await db.execute(
        select(GoogleAccount).options(selectinload(GoogleAccount.outlets))
        .where(GoogleAccount.id == account_id)
    )
    return result.scalar_one_or_none()


async def get_or_create_google_account(db: AsyncSession, email: Optional[str] = None) -> GoogleAccount:
    if email:
        result = await db.execute(
            select(GoogleAccount).where(GoogleAccount.email == email)
        )
        existing = result.scalar_one_or_none()
        if existing:
            return existing
    account = GoogleAccount(email=email)
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return account
