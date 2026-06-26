import os
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from app.database.session import get_db
from app.database.models import Template, PostLog
from app.schemas.schemas import SpecialCreate, OutletCreate, OutletUpdate, TemplateCreate, CompanyCreate, CompanyUpdate
from app.services.outlet_service import (
    get_outlets, get_outlet, create_outlet, update_outlet,
    get_google_accounts, get_or_create_google_account,
)
from app.services.company_service import get_companies, create_company, update_company
from app.services.post_service import (
    get_post_logs, get_specials, create_special, generate_and_post,
)
from app.services.gbp_service import fetch_analytics, fetch_reviews, fetch_local_posts, get_valid_token
from app.services.template_service import TEMPLATE_OPTIONS

router = APIRouter(tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")

COLORS = [
    {"value": "#D4645C", "label": "Warm Red"},
    {"value": "#E91E63", "label": "Pink"},
    {"value": "#9C27B0", "label": "Violet"},
    {"value": "#FF6F00", "label": "Amber"},
    {"value": "#C9A96E", "label": "Gold"},
    {"value": "#4CAF50", "label": "Green"},
    {"value": "#2196F3", "label": "Blue"},
]


async def _load_analytics(outlet):
    account = outlet.google_account
    if not account or not account.get_oauth_token() or not outlet.google_location_id:
        return {"views": 0, "website_clicks": 0, "call_clicks": 0, "direction_requests": 0}
    token = await get_valid_token(account)
    if not token:
        return {"views": 0, "website_clicks": 0, "call_clicks": 0, "direction_requests": 0}
    return await fetch_analytics(token, outlet.google_location_id, days=7)


@router.get("/")
async def dashboard(request: Request, msg: str = "", db=Depends(get_db)):
    outlets = await get_outlets(db)
    companies = await get_companies(db)
    today = date.today()
    accounts = await get_google_accounts(db)

    totals = {"views": 0, "clicks": 0, "calls": 0, "dir": 0}
    outlet_data = []

    for outlet in outlets:
        account = outlet.google_account
        analytics = await _load_analytics(outlet)
        totals["views"] += analytics["views"]
        totals["clicks"] += analytics["website_clicks"]
        totals["calls"] += analytics["call_clicks"]
        totals["dir"] += analytics["direction_requests"]

        specs = await get_specials(db, outlet.id)
        today_s = [s for s in specs if s.post_date == today]

        reviews = []
        if account and account.get_oauth_token() and outlet.google_location_id:
            token = await get_valid_token(account)
            if token:
                reviews = await fetch_reviews(token, outlet.google_location_id)

        outlet_data.append({
            "o": outlet,
            "a": analytics,
            "today": today_s[0] if today_s else None,
            "posted": sum(1 for s in specs if s.is_posted),
            "total": len(specs),
            "templates": outlet.templates,
            "all_specials": specs,
            "reviews": reviews[:5],
        })

    # Group outlets by company with aggregated totals
    companies_with_data = []
    for c in companies:
        c_outlets = [d for d in outlet_data if d["o"].company_id == c.id]
        ct = {"views": 0, "clicks": 0, "calls": 0, "dir": 0, "posted": 0}
        for d in c_outlets:
            ct["views"] += d["a"].get("views", 0)
            ct["clicks"] += d["a"].get("website_clicks", 0)
            ct["calls"] += d["a"].get("call_clicks", 0)
            ct["dir"] += d["a"].get("direction_requests", 0)
            if d["today"] and d["today"].is_posted:
                ct["posted"] += 1
        companies_with_data.append({
            "c": c,
            "outlets": c_outlets,
            "tv": ct["views"],
            "tc": ct["clicks"],
            "tca": ct["calls"],
            "td": ct["dir"],
            "tp": ct["posted"],
        })

    max_cv = max((item["tv"] for item in companies_with_data if item["outlets"]), default=1)
    max_cc = max((item["tc"] for item in companies_with_data if item["outlets"]), default=1)
    max_ca = max((item["tca"] for item in companies_with_data if item["outlets"]), default=1)
    max_cd = max((item["td"] for item in companies_with_data if item["outlets"]), default=1)

    # Outlets with no company
    uncategorized = [d for d in outlet_data if d["o"].company_id is None]

    logs = await get_post_logs(db, limit=10)

    month_specials = []
    from app.database.models import DailySpecial as DSpec
    from sqlalchemy import select as sel
    import calendar as cal_mod
    _, last_day = cal_mod.monthrange(today.year, today.month)
    result = await db.execute(
        sel(DSpec).where(
            DSpec.post_date >= today.replace(day=1),
            DSpec.post_date <= today.replace(day=last_day),
        ).order_by(DSpec.post_date)
    )
    month_specials = list(result.scalars().all())

    outlet_map = {o.id: o.name for o in outlets}
    cal_entries = []
    for s in month_specials:
        cal_entries.append({"date": s.post_date.isoformat(), "title": s.title[:30], "outlet": outlet_map.get(s.outlet_id, f"#{s.outlet_id}"), "status": s.status})

    max_views = max((d["a"].get("views", 0) for d in outlet_data), default=1)
    max_clicks = max((d["a"].get("website_clicks", 0) for d in outlet_data), default=1)
    max_calls = max((d["a"].get("call_clicks", 0) for d in outlet_data), default=1)
    max_dir = max((d["a"].get("direction_requests", 0) for d in outlet_data), default=1)

    return templates.TemplateResponse(request, "dashboard.html", {
        "data": outlet_data,
        "companies": companies_with_data,
        "uncategorized": uncategorized,
        "today": today,
        "tv": totals["views"],
        "tc": totals["clicks"],
        "tca": totals["calls"],
        "td": totals["dir"],
        "tp": sum(1 for d in outlet_data if d["today"] and d["today"].is_posted),
        "logs": logs,
        "msg": msg,
        "accounts": accounts,
        "colors": COLORS,
        "presets": TEMPLATE_OPTIONS,
        "max_views": max_views,
        "max_clicks": max_clicks,
        "max_calls": max_calls,
        "max_dir": max_dir,
        "cal": cal_entries,
        "raw_companies": companies,
        "max_cv": max_cv,
        "max_cc": max_cc,
        "max_ca": max_ca,
        "max_cd": max_cd,
        "outlet_map": outlet_map,
    })


@router.post("/companies/new")
async def create_new_company(name: str = Form(...), db=Depends(get_db)):
    data = CompanyCreate(name=name)
    await create_company(db, data)
    return RedirectResponse(url="/?msg=Company created", status_code=303)


@router.post("/companies/{cid}/edit")
async def edit_company(cid: int, name: str = Form(...), db=Depends(get_db)):
    data = CompanyUpdate(name=name)
    await update_company(db, cid, data)
    return RedirectResponse(url="/?msg=Company renamed", status_code=303)


@router.post("/companies/{cid}/outlets/new")
async def create_outlet_for_company(
    cid: int,
    name: str = Form(...),
    google_account_email: str = Form(""),
    google_location_id: str = Form(""),
    google_account_id: int = Form(0),
    timezone: str = Form("UTC"),
    accent_color: str = Form("#D4645C"),
    post_time: str = Form("09:00"),
    db=Depends(get_db),
):
    data = OutletCreate(
        name=name,
        company_id=cid,
        google_account_email=google_account_email or None,
        google_location_id=google_location_id or None,
        google_account_id=google_account_id if google_account_id > 0 else None,
        timezone=timezone,
        accent_color=accent_color,
        post_time=post_time,
    )
    await create_outlet(db, data)
    return RedirectResponse(url="/?msg=Outlet created", status_code=303)


@router.post("/companies/{cid}/delete")
async def delete_company(cid: int, db=Depends(get_db)):
    from app.services.company_service import delete_company as del_comp
    await del_comp(db, cid)
    return RedirectResponse(url="/?msg=Company deleted", status_code=303)


@router.post("/outlets/new")
async def create_new_outlet(
    name: str = Form(...),
    google_account_email: str = Form(""),
    google_location_id: str = Form(""),
    google_account_id: int = Form(0),
    timezone: str = Form("UTC"),
    accent_color: str = Form("#D4645C"),
    post_time: str = Form("09:00"),
    db=Depends(get_db),
):
    data = OutletCreate(
        name=name,
        google_account_email=google_account_email or None,
        google_location_id=google_location_id or None,
        google_account_id=google_account_id if google_account_id > 0 else None,
        timezone=timezone,
        accent_color=accent_color,
        post_time=post_time,
    )
    await create_outlet(db, data)
    return RedirectResponse(url="/?msg=Outlet created", status_code=303)


@router.post("/outlets/{oid}/edit")
async def edit_outlet(
    oid: int,
    name: str = Form(...),
    google_account_email: str = Form(""),
    google_location_id: str = Form(""),
    google_account_id: int = Form(0),
    timezone: str = Form("UTC"),
    accent_color: str = Form("#D4645C"),
    post_time: str = Form("09:00"),
    is_active: bool = Form(True),
    db=Depends(get_db),
):
    data = OutletUpdate(
        name=name,
        google_account_email=google_account_email or None,
        google_location_id=google_location_id or None,
        google_account_id=google_account_id if google_account_id > 0 else None,
        timezone=timezone,
        accent_color=accent_color,
        post_time=post_time,
        is_active=is_active,
    )
    await update_outlet(db, oid, data)
    return RedirectResponse(url="/?msg=Outlet updated", status_code=303)


@router.post("/outlets/{oid}/post-now")
async def quick_post(oid: int, title: str = Form(...), description: str = Form(""),
                     price: float = Form(0.0), orig: float = Form(0.0),
                     date_str: str = Form(...), image: UploadFile = File(None),
                     platforms: str = Form("google"),
                     db=Depends(get_db)):
    outlet = await get_outlet(db, oid)
    if not outlet:
        return RedirectResponse(url="/?msg=Outlet not found", status_code=303)

    data = SpecialCreate(
        title=title, description=description or None,
        price=price if price > 0 else None,
        original_price=orig if orig > 0 else None,
        post_date=date.fromisoformat(date_str),
    )
    special = await create_special(db, oid, data)

    if image and image.filename:
        img_dir = f"static/images/{oid}"
        os.makedirs(img_dir, exist_ok=True)
        ext = os.path.splitext(image.filename)[1] or ".jpg"
        img_path = f"{img_dir}/{special.id}_{special.post_date.isoformat()}{ext}"
        content = await image.read()
        with open(img_path, "wb") as f:
            f.write(content)
        special.source_image_path = img_path
        await db.commit()
        from app.services.image_service import enhance_image
        enhance_image(img_path)

    ok = await generate_and_post(db, special.id, platforms=platforms)

    msg = f"Posted: {special.title}" if ok else f"Failed: {special.title}"
    return RedirectResponse(url=f"/?msg={msg}", status_code=303)


@router.post("/outlets/{oid}/post-existing/{sid}")
async def post_existing(oid: int, sid: int, db=Depends(get_db)):
    ok = await generate_and_post(db, sid)
    msg = "Posted!" if ok else "Post failed"
    return RedirectResponse(url=f"/?msg={msg}", status_code=303)


@router.post("/outlets/{oid}/template/new")
async def create_template(
    oid: int,
    name: str = Form(...),
    body_template: str = Form(...),
    cta_type: str = Form("LEARN_MORE"),
    cta_url: str = Form(""),
    topic_type: str = Form("STANDARD"),
    db=Depends(get_db),
):
    template = Template(
        outlet_id=oid,
        name=name,
        body_template=body_template,
        cta_url=cta_url or None,
        cta_type=cta_type,
        topic_type=topic_type,
    )
    db.add(template)
    await db.commit()
    return RedirectResponse(url="/?msg=Template created", status_code=303)


@router.post("/outlets/{oid}/delete")
async def delete_outlet(oid: int, db=Depends(get_db)):
    from app.database.models import Outlet, DailySpecial, Template as Tmpl
    outlet = await db.get(Outlet, oid)
    if outlet:
        await db.execute(delete(PostLog).where(PostLog.outlet_id == oid))
        await db.execute(delete(DailySpecial).where(DailySpecial.outlet_id == oid))
        await db.execute(delete(Tmpl).where(Tmpl.outlet_id == oid))
        await db.delete(outlet)
        await db.commit()
    return RedirectResponse(url="/?msg=Outlet deleted", status_code=303)


@router.post("/templates/{tid}/delete")
async def delete_template(tid: int, db=Depends(get_db)):
    template = await db.get(Template, tid)
    if template:
        await db.delete(template)
        await db.commit()
    return RedirectResponse(url="/?msg=Template deleted", status_code=303)


@router.post("/outlets/{oid}/social-connect")
async def social_connect(oid: int, fb_page_id: str = Form(""), ig_business_id: str = Form(""),
                         fb_page_token: str = Form(""), db=Depends(get_db)):
    from app.database.models import Outlet
    outlet = await db.get(Outlet, oid)
    if outlet:
        outlet.fb_page_id = fb_page_id or None
        outlet.ig_business_id = ig_business_id or None
        outlet.fb_page_token = fb_page_token or None
        await db.commit()
    return RedirectResponse(url="/?msg=Social accounts connected", status_code=303)


@router.post("/outlets/{oid}/review-reply/{rid}")
async def review_reply(oid: int, rid: str, reply_text: str = Form(""), db=Depends(get_db)):
    from app.database.models import Review as RModel
    existing = await db.execute(
        __import__("sqlalchemy").select(RModel).where(RModel.gbp_review_id == rid)
    )
    review = existing.scalar_one_or_none()
    if not review:
        review = RModel(outlet_id=oid, gbp_review_id=rid, reply_text=reply_text, is_replied=True)
        db.add(review)
    else:
        review.reply_text = reply_text
        review.is_replied = True
    await db.commit()
    return RedirectResponse(url="/?msg=Reply saved", status_code=303)


@router.post("/outlets/{oid}/import-gbp")
async def import_gbp_data(oid: int, db=Depends(get_db)):
    from app.database.models import DailySpecial, Review as RModel
    import datetime
    outlet = await get_outlet(db, oid)
    if not outlet:
        return RedirectResponse(url="/?msg=Outlet not found", status_code=303)
    account = outlet.google_account
    if not account:
        return RedirectResponse(url="/?msg=No Google account linked", status_code=303)
    token = await get_valid_token(account)
    if not token:
        return RedirectResponse(url="/?msg=No valid OAuth token", status_code=303)

    count = {"posts": 0, "reviews": 0}

    posts = await fetch_local_posts(token, outlet.google_location_id)
    for p in posts:
        summary = p.get("summary", "") or "Imported post"
        existing = await db.execute(
            __import__("sqlalchemy").select(DailySpecial).where(
                DailySpecial.outlet_id == oid, DailySpecial.gbp_post_id == p["name"]
            )
        )
        if not existing.scalar_one_or_none():
            special = DailySpecial(
                outlet_id=oid,
                title=summary[:200],
                description=None,
                post_date=datetime.date.today(),
                is_posted=True,
                posted_at=datetime.datetime.utcnow(),
                gbp_post_id=p["name"],
                status="posted",
                platforms="google",
            )
            db.add(special)
            count["posts"] += 1

    reviews = await fetch_reviews(token, outlet.google_location_id)
    for r in reviews:
        existing = await db.execute(
            __import__("sqlalchemy").select(RModel).where(RModel.gbp_review_id == r["reviewId"])
        )
        if not existing.scalar_one_or_none():
            try:
                rating = int(r.get("rating", "0").split("/")[-1]) if "/" in str(r.get("rating")) else int(r.get("rating", 0))
            except (ValueError, TypeError):
                rating = 0
            review = RModel(
                outlet_id=oid,
                reviewer_name=r.get("name", "Anonymous"),
                star_rating=rating,
                comment=r.get("comment", ""),
                gbp_review_id=r["reviewId"],
            )
            db.add(review)
            count["reviews"] += 1

    await db.commit()
    msg = f"Imported {count['posts']} posts, {count['reviews']} reviews"
    return RedirectResponse(url=f"/?msg={msg}", status_code=303)
