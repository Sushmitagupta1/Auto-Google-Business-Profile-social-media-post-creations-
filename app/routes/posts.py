import os
from datetime import date

from fastapi import APIRouter, Depends, Request, Form, HTTPException, UploadFile, File
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from app.database.session import get_db
from app.database.models import DailySpecial
from app.schemas.schemas import SpecialCreate
from app.services.outlet_service import get_outlet
from app.services.post_service import (
    get_specials,
    get_special,
    create_special,
    generate_and_post,
    get_post_logs,
)

router = APIRouter(tags=["posts"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/outlets/{outlet_id}/specials")
async def list_specials(
    request: Request, outlet_id: int, db: AsyncSession = Depends(get_db)
):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    specials = await get_specials(db, outlet_id)
    return templates.TemplateResponse(
        request, "specials.html",
        {"outlet": outlet, "specials": specials},
    )


@router.get("/outlets/{outlet_id}/specials/new")
async def new_special_form(
    request: Request, outlet_id: int, db: AsyncSession = Depends(get_db)
):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    today = date.today().isoformat()
    return templates.TemplateResponse(
        request, "special_form.html",
        {
            "outlet": outlet,
            "special": None,
            "today": today,
            "templates": outlet.templates,
        },
    )


@router.post("/outlets/{outlet_id}/specials/new")
async def create_special_form(
    request: Request,
    outlet_id: int,
    title: str = Form(...),
    description: str = Form(""),
    price: float = Form(0.0),
    original_price: float = Form(0.0),
    post_date: str = Form(...),
    template_id: int = Form(0),
    db: AsyncSession = Depends(get_db),
):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")

    data = SpecialCreate(
        title=title,
        description=description or None,
        price=price if price > 0 else None,
        original_price=original_price if original_price > 0 else None,
        post_date=date.fromisoformat(post_date),
        template_id=template_id if template_id > 0 else None,
    )
    await create_special(db, outlet_id, data)
    return RedirectResponse(url=f"/outlets/{outlet_id}/specials", status_code=303)


@router.post("/outlets/{outlet_id}/specials/{special_id}/upload-image")
async def upload_special_image(
    outlet_id: int,
    special_id: int,
    image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    special = await get_special(db, special_id)
    if not special:
        raise HTTPException(404, "Special not found")

    img_dir = f"static/images/{outlet_id}"
    os.makedirs(img_dir, exist_ok=True)
    ext = os.path.splitext(image.filename or ".jpg")[1] or ".jpg"
    img_path = f"{img_dir}/{special_id}_{special.post_date.isoformat()}{ext}"
    content = await image.read()
    with open(img_path, "wb") as f:
        f.write(content)

    special.source_image_path = img_path
    await db.commit()
    return RedirectResponse(url=f"/outlets/{outlet_id}/specials", status_code=303)


@router.post("/outlets/{outlet_id}/specials/{special_id}/post")
async def post_special_now(
    outlet_id: int, special_id: int, db: AsyncSession = Depends(get_db)
):
    success = await generate_and_post(db, special_id)
    return RedirectResponse(
        url=f"/outlets/{outlet_id}/specials",
        status_code=303,
    )


@router.get("/logs")
async def view_logs(
    request: Request,
    outlet_id: int = 0,
    db: AsyncSession = Depends(get_db),
):
    logs = await get_post_logs(db, outlet_id if outlet_id else None)
    from app.services.outlet_service import get_outlets
    outlets = await get_outlets(db)
    return templates.TemplateResponse(
        request, "logs.html",
        {"logs": logs, "outlets": outlets, "selected_outlet": outlet_id},
    )
