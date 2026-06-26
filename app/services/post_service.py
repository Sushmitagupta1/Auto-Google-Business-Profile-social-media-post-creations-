import json
import os
from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import DailySpecial, PostLog, Outlet, Template
from app.schemas.schemas import SpecialCreate
from app.services.image_service import create_special_image, enhance_image
from app.services.template_service import render_post_body
from app.services.gbp_service import create_local_post, get_valid_token, upload_media
from app.services.social_service import post_to_facebook, post_to_instagram
from app.config import settings

IMAGES_DIR = "static/images"


async def get_specials(db: AsyncSession, outlet_id: int) -> List[DailySpecial]:
    result = await db.execute(
        select(DailySpecial)
        .where(DailySpecial.outlet_id == outlet_id)
        .order_by(DailySpecial.post_date.desc())
    )
    return list(result.scalars().all())


async def get_special(db: AsyncSession, special_id: int) -> Optional[DailySpecial]:
    result = await db.execute(select(DailySpecial).where(DailySpecial.id == special_id))
    return result.scalar_one_or_none()


async def create_special(db: AsyncSession, outlet_id: int, data: SpecialCreate) -> DailySpecial:
    special = DailySpecial(
        outlet_id=outlet_id,
        template_id=data.template_id,
        title=data.title,
        description=data.description,
        price=data.price,
        original_price=data.original_price,
        post_date=data.post_date,
        status="pending",
    )
    db.add(special)
    await db.commit()
    await db.refresh(special)
    return special


async def get_pending_specials_for_date(db: AsyncSession, post_date: date) -> List[DailySpecial]:
    result = await db.execute(
        select(DailySpecial)
        .where(
            and_(
                DailySpecial.post_date == post_date,
                DailySpecial.is_posted == False,
                DailySpecial.status == "pending",
            )
        )
        .order_by(DailySpecial.outlet_id)
    )
    return list(result.scalars().all())


async def generate_and_post(db: AsyncSession, special_id: int, platforms: str = "google") -> bool:
    special = await get_special(db, special_id)
    if not special:
        return False

    outlet = special.outlet
    if not outlet.is_active:
        return False

    account = outlet.google_account
    if not account:
        await _mark_failed(db, special, "No Google account linked to outlet")
        return False
    token = await get_valid_token(account)
    if not token:
        await _mark_failed(db, special, "No valid OAuth token for outlet")
        return False

    template = None
    if special.template_id:
        result = await db.execute(select(Template).where(Template.id == special.template_id))
        template = result.scalar_one_or_none()

    template_text = template.body_template if template else (
        "{{ title }}\n\n"
        "{% if description %}{{ description }}\n\n{% endif %}"
        "{% if price %}Price: {{ price }}{% endif %}"
        "{% if original_price and price %} (was {{ original_price }}){% endif %}"
        "{% if discount_pct %} — Save {{ discount_pct }}%{% endif %}\n\n"
        "Available today at {{ outlet_name }}!"
    )

    summary = render_post_body(
        template_text=template_text,
        outlet_name=outlet.name,
        title=special.title,
        description=special.description,
        price=special.price,
        original_price=special.original_price,
        discount_pct=special.discount_pct,
        post_date=special.post_date,
    )

    os.makedirs(IMAGES_DIR, exist_ok=True)
    image_filename = f"{outlet.id}_{special.post_date.isoformat()}_{special.id}.jpg"
    image_path = os.path.join(IMAGES_DIR, image_filename)

    source_image = special.source_image_path
    if source_image and not os.path.exists(source_image):
        source_image = None
    if source_image:
        enhance_image(source_image)

    final_image_path = create_special_image(
        title=special.title,
        outlet_name=outlet.name,
        price=special.price,
        original_price=special.original_price,
        discount_pct=special.discount_pct,
        accent_color=outlet.accent_color,
        post_date=special.post_date,
        source_image_path=source_image,
        output_path=image_path,
    )

    cta_type = template.cta_type if template else "LEARN_MORE"
    cta_url = template.cta_url if template else ""
    topic_type = template.topic_type if template else "STANDARD"

    media_key = None
    if final_image_path and os.path.exists(final_image_path):
        media_key = await upload_media(
            outlet.google_location_id, token, final_image_path,
        )

    result = await create_local_post(
        location_id=outlet.google_location_id,
        access_token=token,
        summary=summary,
        topic_type=topic_type,
        cta_type=cta_type,
        cta_url=cta_url,
        media_key=media_key,
    )

    log_entry = PostLog(
        outlet_id=outlet.id,
        special_id=special.id,
        status="success" if result and "name" in result else "failed",
        gbp_response=str(result) if result else None,
        error_message=result.get("detail") if result and "error" in result else None,
    )
    db.add(log_entry)

    gbp_ok = result and "name" in result
    social_results = {}

    if gbp_ok:
        special.is_posted = True
        special.posted_at = datetime.utcnow()
        special.gbp_post_id = result["name"]
        special.status = "posted"
        special.image_path = final_image_path

    if "facebook" in platforms and outlet.fb_page_id and outlet.fb_page_token:
        fb_id = await post_to_facebook(outlet.fb_page_id, outlet.fb_page_token, summary, final_image_path)
        social_results["fb"] = fb_id

    if "instagram" in platforms and outlet.ig_business_id and outlet.fb_page_token:
        ig_id = await post_to_instagram(outlet.ig_business_id, outlet.fb_page_token, summary, final_image_path)
        social_results["ig"] = ig_id

    if social_results:
        special.platform_post_ids = json.dumps(social_results)
    special.platforms = platforms

    await db.commit()

    return gbp_ok or bool(social_results)


async def _mark_failed(db: AsyncSession, special: DailySpecial, reason: str):
    special.status = "failed"
    special.error_log = reason
    log_entry = PostLog(
        outlet_id=special.outlet_id,
        special_id=special.id,
        status="failed",
        error_message=reason,
    )
    db.add(log_entry)
    await db.commit()


async def get_today_stats(db: AsyncSession) -> dict:
    today = date.today()
    result = await db.execute(select(DailySpecial).where(DailySpecial.post_date == today))
    specials = list(result.scalars().all())
    total = len(specials)
    posted = sum(1 for s in specials if s.is_posted)
    pending = sum(1 for s in specials if s.status == "pending")
    failed = sum(1 for s in specials if s.status == "failed")
    return {"total": total, "posted": posted, "pending": pending, "failed": failed}


async def get_post_logs(
    db: AsyncSession, outlet_id: Optional[int] = None, limit: int = 50
) -> List[PostLog]:
    query = select(PostLog).order_by(PostLog.created_at.desc()).limit(limit)
    if outlet_id:
        query = query.where(PostLog.outlet_id == outlet_id)
    result = await db.execute(query)
    return list(result.scalars().all())
