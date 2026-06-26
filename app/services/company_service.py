from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.models import Company, Outlet
from app.schemas.schemas import CompanyCreate, CompanyUpdate


async def get_companies(db: AsyncSession) -> List[Company]:
    result = await db.execute(
        select(Company)
        .options(selectinload(Company.outlets))
        .order_by(Company.name)
    )
    return list(result.scalars().all())


async def get_company(db: AsyncSession, company_id: int) -> Optional[Company]:
    result = await db.execute(
        select(Company)
        .options(selectinload(Company.outlets))
        .where(Company.id == company_id)
    )
    return result.scalar_one_or_none()


async def create_company(db: AsyncSession, data: CompanyCreate) -> Company:
    company = Company(name=data.name)
    db.add(company)
    await db.commit()
    await db.refresh(company)
    return company


async def update_company(db: AsyncSession, company_id: int, data: CompanyUpdate) -> Optional[Company]:
    company = await get_company(db, company_id)
    if not company:
        return None
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(company, key, value)
    await db.commit()
    await db.refresh(company)
    return company


async def delete_company(db: AsyncSession, company_id: int) -> bool:
    company = await get_company(db, company_id)
    if not company:
        return False
    await db.delete(company)
    await db.commit()
    return True
