from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from app.database.session import get_db
from app.schemas.schemas import OutletCreate, OutletUpdate
from app.services.outlet_service import (
    get_outlets,
    get_outlet,
    create_outlet,
    update_outlet,
    delete_outlet,
    get_google_accounts,
)

router = APIRouter(prefix="/outlets", tags=["outlets"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/")
async def list_outlets(request: Request, db: AsyncSession = Depends(get_db)):
    outlets = await get_outlets(db)
    return templates.TemplateResponse(
        request, "outlets.html", {"outlets": outlets}
    )


@router.get("/new")
async def new_outlet_form(request: Request, db: AsyncSession = Depends(get_db)):
    accounts = await get_google_accounts(db)
    return templates.TemplateResponse(
        request, "outlet_form.html",
        {
            "outlet": None,
            "accounts": accounts,
            "colors": [
                {"value": "#D4645C", "label": "Warm Red"},
                {"value": "#E91E63", "label": "Pink"},
                {"value": "#9C27B0", "label": "Violet"},
                {"value": "#FF6F00", "label": "Amber"},
                {"value": "#C9A96E", "label": "Gold"},
                {"value": "#4CAF50", "label": "Green"},
                {"value": "#2196F3", "label": "Blue"},
            ],
        },
    )


@router.post("/new")
async def create_outlet_form(
    request: Request,
    name: str = Form(...),
    google_account_email: str = Form(""),
    google_location_id: str = Form(""),
    google_account_id: int = Form(0),
    timezone: str = Form("UTC"),
    accent_color: str = Form("#D4645C"),
    post_time: str = Form("09:00"),
    db: AsyncSession = Depends(get_db),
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
    return RedirectResponse(url="/outlets/", status_code=303)


@router.get("/{outlet_id}")
async def outlet_detail(request: Request, outlet_id: int, db: AsyncSession = Depends(get_db)):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    oauth_url = ""
    if outlet.id:
        try:
            oauth_url = build_oauth_url(str(outlet.id))
        except ValueError:
            oauth_url = ""
    return templates.TemplateResponse(
        request, "outlet_detail.html",
        {"outlet": outlet, "oauth_url": oauth_url},
    )


@router.get("/{outlet_id}/edit")
async def edit_outlet_form(request: Request, outlet_id: int, db: AsyncSession = Depends(get_db)):
    outlet = await get_outlet(db, outlet_id)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    accounts = await get_google_accounts(db)
    return templates.TemplateResponse(
        request, "outlet_form.html",
        {
            "outlet": outlet,
            "accounts": accounts,
            "colors": [
                {"value": "#D4645C", "label": "Warm Red"},
                {"value": "#E91E63", "label": "Pink"},
                {"value": "#9C27B0", "label": "Violet"},
                {"value": "#FF6F00", "label": "Amber"},
                {"value": "#C9A96E", "label": "Gold"},
                {"value": "#4CAF50", "label": "Green"},
                {"value": "#2196F3", "label": "Blue"},
            ],
        },
    )


@router.post("/{outlet_id}/edit")
async def update_outlet_form(
    request: Request,
    outlet_id: int,
    name: str = Form(...),
    google_account_email: str = Form(""),
    google_location_id: str = Form(""),
    google_account_id: int = Form(0),
    timezone: str = Form("UTC"),
    accent_color: str = Form("#D4645C"),
    post_time: str = Form("09:00"),
    is_active: bool = Form(True),
    db: AsyncSession = Depends(get_db),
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
    outlet = await update_outlet(db, outlet_id, data)
    if not outlet:
        raise HTTPException(404, "Outlet not found")
    return RedirectResponse(url=f"/outlets/{outlet_id}", status_code=303)


@router.post("/{outlet_id}/delete")
async def delete_outlet_route(outlet_id: int, db: AsyncSession = Depends(get_db)):
    await delete_outlet(db, outlet_id)
    return RedirectResponse(url="/outlets/", status_code=303)
